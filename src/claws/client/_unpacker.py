"""Serialization and deserialization utilities for PyRogue registers.

Provides typed unpackers for register values, including integers, enums,
NumPy arrays, and device read/write requests.
"""

import pickle
from enum import IntEnum, IntFlag, StrEnum, unique
from logging import getLogger
from typing import Protocol, cast

import numpy as np
import numpy.typing as npt

from claws.definitions import EPICS_STRING_SIZE
from claws.errors import UnpackerError

_LOG = getLogger(__name__)


@unique
class Access(IntFlag):
    """Register access permissions."""

    RO = 1
    """Read-only access."""

    WO = 2
    """Write-only access."""

    RW = RO | WO
    """Read/write access."""


@unique
class Command(StrEnum):
    """PyRogue register operation commands."""

    VALUE = "value"
    """Read cached value."""

    GET = "get"
    """Read value from the device."""

    SET = "set"
    """Write value to the device."""


class UnpackProtocol[ValueType](Protocol):
    """Protocol for register value serialization and deserialization."""

    def unpack(self, response: bytes) -> ValueType:
        """Deserialize and validate a register response.

        Parameters
        ----------
        response : bytes
            Serialized register response.

        Returns
        -------
        ValueType
            Deserialized register value.
        """
        ...

    def pack(self, path: str, cmd: Command, value: ValueType) -> bytes:
        """Serialize a register write request.

        Parameters
        ----------
        path : str
            PyRogue device tree path.
        cmd : Command
            Register operation command.
        value : ValueType
            Value to serialize.

        Returns
        -------
        bytes
            Serialized register request.
        """
        ...


def _pickle_load[T](response: bytes, expected_type: type[T]) -> T:
    """Deserialize and validate a pickled response.

    Parameters
    ----------
    response : bytes
        Pickled response.
    expected_type : type[T]
        Expected response type.

    Returns
    -------
    T
        Deserialized response.

    Raises
    ------
    UnpackerError
        If the server returned an exception or the response has an
        unexpected type.
    """
    unpacked = pickle.loads(response)

    if isinstance(unpacked, Exception):
        raise UnpackerError("Server execution failed!") from unpacked

    if not isinstance(unpacked, expected_type):
        raise UnpackerError(
            f"Expected {expected_type.__name__}, got {type(unpacked).__name__}"
        )

    return unpacked


def _pack_no_conversion(path: str, cmd: Command, value: object) -> bytes:
    """Serialize a register write request without value conversion.

    Parameters
    ----------
    path : str
        PyRogue device tree path.
    cmd : Command
        Register operation command.
    value : object
        Value to serialize.

    Returns
    -------
    bytes
        Pickle-serialized register request.
    """
    return pickle.dumps(
        {
            "path": path,
            "attr": cmd.value,
            "args": (value,),
            "kwargs": {},
        }
    )


class UnpackIntEnum[T: IntEnum]:
    """Unpacker for integer-backed enumerations."""

    __slots__ = ["_enum_type"]

    def __init__(self, enum_type: type[T]) -> None:
        """Initialize the enum unpacker.

        Parameters
        ----------
        enum_type : type[T]
            Enumeration type used for value conversion.
        """
        self._enum_type = enum_type

    def pack(self, path: str, cmd: Command, value: IntEnum) -> bytes:
        """Serialize an enumeration value into a write request.

        Parameters
        ----------
        path : str
            PyRogue device tree path.
        cmd : Command
            Register operation command.
        value : IntEnum
            Enumeration value to serialize.

        Returns
        -------
        bytes
            Serialized register request.
        """
        return _pack_no_conversion(path, cmd, value)

    def unpack(self, response: bytes) -> T:
        """Deserialize an integer into the configured enumeration.

        Boolean responses are converted to integers before enum conversion.

        Parameters
        ----------
        response : bytes
            Pickled integer or boolean response.

        Returns
        -------
        T
            Converted enumeration value.

        Raises
        ------
        UnpackerError
            If the response is invalid or cannot be converted to the enum.
        """
        unpacked = pickle.loads(response)

        if isinstance(unpacked, Exception):
            raise UnpackerError("Server execution failed!") from unpacked

        if isinstance(unpacked, bool):
            unpacked = 0 if not unpacked else 1

        if not isinstance(unpacked, int):
            raise UnpackerError(
                f"Invalid type! Expected int, got: {type(unpacked).__name__}!"
            )

        try:
            return self._enum_type(unpacked)
        except ValueError as err:
            raise UnpackerError(
                f"'{unpacked}' can not be converted to a "
                f"'{self._enum_type.__name__}' enum!"
            ) from err


class UnpackInt:
    """Unpacker for signed or unsigned integers of a specified bit width."""

    __slots__ = ["_max", "_min", "_size", "_unsigned"]

    def __init__(
        self,
        unsigned: bool = True,
        bits: int = 32,
        lower: int | None = None,
        upper: int | None = None,
    ):
        """Initialize the integer unpacker.

        Parameters
        ----------
        unsigned : bool, default=True
            Whether the integer is unsigned.
        bits : int, default=32
            Integer bit width.
        lower: int | None, default = None
            min value, if None generates the min int value depending on unsigned flag
        upper: int | None, default = None
            max value, if None generates the max int value depending on unsigned flag
        """
        self._unsigned = unsigned
        self._size = bits

        self._min = 0 if self._unsigned else -(2 ** (self._size - 1))
        self._max = (
            2**self._size - 1 if self._unsigned else 2 ** (self._size - 1) - 1
        )

        if lower is not None:
            assert self._min <= lower, (
                f"'lower' ({hex(lower)}) is not represenable with {self._size} bit"
                f" {'unsigned' if self._unsigned else 'signed'} integer!"
            )
            self._min = lower

        if upper is not None:
            assert self._max >= lower, (
                f"'upper' ({hex(upper)}) is not represenable with {self._size} bit"
                f" {'unsigned' if self._unsigned else 'signed'} integer!"
            )
            self._max = upper

    def pack(self, path: str, cmd: Command, value: int) -> bytes:
        """Validate and serialize an integer write request.

        Parameters
        ----------
        path : str
            PyRogue device tree path.
        cmd : Command
            Register operation command.
        value : int
            Integer value to serialize.

        Returns
        -------
        bytes
            Serialized register request.

        Raises
        ------
        UnpackerError
            If the integer exceeds the configured bit width or range.
        """
        if value.bit_length() > self._size:
            raise UnpackerError(
                f"Given Integer requires at least {value.bit_length()} bits! "
                f"register size: {self._size} bits!"
            )
        if not self._min <= value <= self._max:
            raise UnpackerError(
                f"Integer out of range! Expected value within [{self._min}, {self._max}], "
                f"got {value}!"
            )
        return _pack_no_conversion(path, cmd, value)

    def unpack(self, response: bytes) -> int:
        """Deserialize and validate an integer response.

        Parameters
        ----------
        response : bytes
            Pickled integer response.

        Returns
        -------
        int
            Validated integer value.

        Raises
        ------
        UnpackerError
            If the response is invalid or outside the configured range.
        """
        unpacked = _pickle_load(response, int)

        if self._unsigned and unpacked < 0:
            raise UnpackerError(f"Expected unsigned int, got {unpacked}!")

        if not self._min <= unpacked <= self._max:
            raise UnpackerError(
                f"Integer out of range! Expected [{self._min}, {self._max}], "
                f"got {unpacked}!"
            )

        return unpacked


class UnpackNumpyArray[T: np.generic]:
    """Unpacker for NumPy arrays with a fixed dtype and element count."""

    __slots__ = ["_expected_dtype", "_expected_size"]

    def __init__(
        self,
        expected_dtype: type[T],
        expected_size: int | None,
    ) -> None:
        """Initialize the NumPy array unpacker.

        Parameters
        ----------
        expected_dtype : type[T]
            Expected array element dtype.
        expected_size : int | None
            Expected number of array elements, None if dynamic.
        """
        self._expected_dtype = np.dtype(expected_dtype)
        self._expected_size = expected_size

    def pack(self, path: str, cmd: Command, value: npt.NDArray[T]) -> bytes:
        """Validate and serialize a NumPy array write request.

        Parameters
        ----------
        path : str
            PyRogue device tree path.
        cmd : Command
            Register operation command.
        value : npt.NDArray[T]
            Array to serialize.

        Returns
        -------
        bytes
            Serialized register request.

        Raises
        ------
        UnpackerError
            If the array has an unexpected dtype or size.
        """
        if (
            self._expected_size is not None
            and value.size != self._expected_size
        ):
            raise UnpackerError(
                f"Expected size {self._expected_size}, got: {value.size}!"
            )
        if value.dtype != self._expected_dtype:
            raise UnpackerError(
                f"Expected size '{self._expected_dtype}', got: '{value.dtype}'!"
            )

        return _pack_no_conversion(path, cmd, value)

    def unpack(self, response: bytes) -> npt.NDArray[T]:
        """Deserialize and validate a NumPy array response.

        Parameters
        ----------
        response : bytes
            Pickled NumPy array response.

        Returns
        -------
        npt.NDArray[T]
            Validated NumPy array.

        Raises
        ------
        UnpackerError
            If the response is not an array or has an unexpected dtype
            or number of elements.
        """
        unpacked = _pickle_load(response, np.ndarray)

        if unpacked.dtype != self._expected_dtype:
            raise UnpackerError(
                f"Expected dtype {self._expected_dtype}, got {unpacked.dtype}"
            )

        if (
            self._expected_size is not None
            and unpacked.size != self._expected_size
        ):
            raise UnpackerError(
                f"Expected array size {self._expected_size}, "
                f"got {unpacked.size}"
            )

        return cast(npt.NDArray[T], unpacked)


class UnpackReadWriteRequest:
    """Unpacker for PyRogue device read/write requests."""

    __slots__: list[str] = []

    def pack(self, path: str, cmd: Command, value: bool) -> bytes:
        """Serialize a device read/write request.

        Parameters
        ----------
        path : str
            PyRogue device tree path.
        cmd : Command
            Register operation command.
        value : bool
            Request value.

        Returns
        -------
        bytes
            Serialized device request.
        """
        return _pack_no_conversion(path, cmd, value)

    def unpack(self, response: bytes) -> bool:
        """Validate a device read/write response.

        Parameters
        ----------
        response : bytes
            Pickled server response.

        Returns
        -------
        bool
            Always returns True if the server response does not contain
            an exception.

        Raises
        ------
        UnpackerError
            If the server returned an exception.
        """
        unpacked = pickle.loads(response)
        if isinstance(unpacked, Exception):
            raise UnpackerError("Server execution failed!") from unpacked

        return True


class UnpackFloat:
    """Unpacker for floating-point register values."""

    __slots__: list[str] = []

    def pack(self, path: str, cmd: Command, value: float) -> bytes:
        """Serialize a floating-point register write request.

        Parameters
        ----------
        path : str
            PyRogue device tree path.
        cmd : Command
            Register operation command.
        value : float
            Floating-point value to serialize.

        Returns
        -------
        bytes
            Serialized register request.
        """
        return _pack_no_conversion(path, cmd, value)

    def unpack(self, response: bytes) -> float:
        """Deserialize a floating-point register response.

        Parameters
        ----------
        response : bytes
            Pickled floating-point response.

        Returns
        -------
        float
            Deserialized floating-point value.

        Raises
        ------
        UnpackerError
            If the server returned an exception or the response
            has an unexpected type.
        """
        unpacked = _pickle_load(response, float)
        return unpacked


class UnpackString:
    """Unpacker for string register values."""

    __slots__: list[str] = ["_size"]

    def __init__(self, size: int = EPICS_STRING_SIZE) -> None:
        """Initialize the string unpacker.

        Parameters
        ----------
        size : int, default=:const:`~claws.definitions.EPICS_STRING_SIZE`
            Maximum string length.
        """
        self._size = size

    def pack(self, path: str, cmd: Command, value: str) -> bytes:
        """Serialize a string register write request.

        Parameters
        ----------
        path : str
            PyRogue device tree path.
        cmd : Command
            Register operation command.
        value : str
            String value to serialize.

        Returns
        -------
        bytes
            Serialized register request.
        """
        if len(value) > self._size:
            _LOG.warning(
                f"Given string '{value}' is longer then {self._size}! "
                f"The string will be cut off at {self._size} chars!"
            )
            return _pack_no_conversion(
                path, cmd, str(value[:self._size])
            )
        return _pack_no_conversion(path, cmd, value)

    def unpack(self, response: bytes) -> str:
        """Deserialize and validate a string register response.

        Parameters
        ----------
        response : bytes
            Pickled string response.

        Returns
        -------
        str
            Deserialized string, truncated to the expected number of
            characters if necessary.

        Raises
        ------
        UnpackerError
            If the server returned an exception or the response
            has an unexpected type.
        """
        unpacked = _pickle_load(response, str)
        if len(unpacked) > self._size:
            _LOG.warning(
                f"Unpacked string '{unpacked}' is longer then {self._size}! "
                f"The string will be cut off at {self._size} chars!"
            )
            return str(unpacked[:self._size])
        return unpacked
