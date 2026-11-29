"""PyRogue register definitions and request generation.

Provides a generic register definition with read/write access permissions
and serialization of register requests.
"""

import pickle
from dataclasses import dataclass

from ._unpacker import UnpackProtocol, Command, Access


@dataclass(slots=True, frozen=True)
class Register[ValueType]:
    """Definition of a register with read and write access.

    Parameters
    ----------
    access : Access
        Register access permissions.
    path : str
        PyRogue device tree path to the register.
    unpacker : UnpackProtocol[ValueType]
        Handles value serialization and validation.

    Notes
    -----
    By default, read requests access cached values only.
    """

    access: Access
    """Register access permissions."""

    path: str
    """PyRogue device tree path."""

    unpacker: UnpackProtocol[ValueType]
    """Handles value serialization and validation."""

    def generate_get_request(self, cmd: Command = Command.VALUE) -> bytes:
        """Generate a serialized register read request.

        Parameters
        ----------
        cmd : Command, default=Command.VALUE
            Register attribute to read.

        Returns
        -------
        bytes
            Serialized read request.
        """
        assert Access.RO in self.access, (
            f"Register `{self.path}` does not have read permission!"
        )

        return pickle.dumps(
            {
                "path": self.path,
                "attr": cmd.value,
                "args": (),
                "kwargs": {},
            }
        )

    def generate_set_request(
        self, value: ValueType, cmd: Command = Command.SET
    ) -> bytes:
        """Generate a serialized register write request.

        Parameters
        ----------
        value : ValueType
            Value to write.
        cmd : Command, default=Command.SET
            Register command to execute.

        Returns
        -------
        bytes
            Serialized write request.
        """
        assert Access.WO in self.access, (
            f"Register {self.path} does not have write permission!"
        )
        return self.unpacker.pack(self.path, cmd, value)
