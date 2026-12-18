"""Protocols for abort dump serialization and input/output operations.

Defines interfaces for serializing and deserializing abort dumps, as well as
synchronous and asynchronous input/output implementations.
"""

from typing import Protocol

from claws.data._abort_dump import AbortDump


class SerializerProtocol(Protocol):
    """Interface for serializing abort dumps."""

    def serialize(self, dump: AbortDump) -> bytes:
        """Serialize an abort dump into bytes.

        Parameters
        ----------
        dump : AbortDump
            Abort dump to serialize.

        Returns
        -------
        bytes
            Serialized abort dump payload.
        """
        ...


class DeserializerProtocol(Protocol):
    """Interface for deserializing abort dump payloads."""

    def deserialize(self, payload: bytes) -> AbortDump:
        """Deserialize a payload into an abort dump.

        Parameters
        ----------
        payload : bytes
            Serialized abort dump payload.

        Returns
        -------
        AbortDump
            Deserialized abort dump.
        """
        ...


class OutputProtocol(Protocol):
    """Interface for asynchronous abort dump output."""

    async def open(self) -> None:
        """Initialize the output."""
        ...

    async def close(self) -> None:
        """Close the output and release any resources."""
        ...

    async def write(self, payload: bytes) -> None:
        """Write a serialized abort dump payload.

        Parameters
        ----------
        payload : bytes
            Serialized abort dump payload.
        """
        ...


class AsyncInputProtocol(Protocol):
    """Interface for asynchronous abort dump input."""

    async def open(self) -> None:
        """Initialize the input."""
        ...

    async def close(self) -> None:
        """Close the input and release any resources."""
        ...

    async def read(self) -> AbortDump:
        """Read and deserialize an abort dump.

        Returns
        -------
        AbortDump
            Read abort dump.
        """
        ...


class InputProtocol(Protocol):
    """Interface for synchronous abort dump input."""

    def open(self) -> None:
        """Initialize the input."""
        ...

    def close(self) -> None:
        """Close the input and release any resources."""
        ...

    def read(self) -> AbortDump:
        """Read and deserialize an abort dump.

        Returns
        -------
        AbortDump
            Read abort dump.
        """
        ...
