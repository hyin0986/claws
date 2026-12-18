"""Register definitions for FPGA and Rogue version information.

Defines the read-only registers used to retrieve the FPGA version, FPGA
Git commit SHA, and Rogue software version.
"""

from dataclasses import dataclass
from typing import Final

from claws.definitions import EPICS_STRING_SIZE

from ._register import Register
from ._register_group import RegisterGroup
from ._unpacker import Access, UnpackInt, UnpackProtocol, UnpackString


_SHORT_COMMIT_SHA_SIZE: Final[int] = 7

_UNPACK_COMMIT_SHA: Final[UnpackProtocol[str]] = UnpackString(
    size=_SHORT_COMMIT_SHA_SIZE
)
_UNPACK_VERSION: Final[UnpackProtocol[str]] = UnpackString(
    size=EPICS_STRING_SIZE
)
_UNPACK_FPGA_VERSION: Final[UnpackProtocol[int]] = UnpackInt(
    unsigned=True,
    bits=32,
)


FPGA_VERSION_REGISTER: Register[int] = Register(
    access=Access.RO,
    path="Zynq7SoC.AxiSocCore.AxiVersion.FpgaVersion",
    unpacker=_UNPACK_FPGA_VERSION,
)
"""Register containing the FPGA version number."""

FPGA_COMMIT_SHA_REGISTER: Register[str] = Register(
    access=Access.RO,
    path="Zynq7SoC.AxiSocCore.AxiVersion.GitHashShort",
    unpacker=_UNPACK_COMMIT_SHA,
)
"""Register containing the short FPGA Git commit SHA."""

ROGUE_VERSION_REGISTER: Register[str] = Register(
    access=Access.RO,
    path="RogueVersion",
    unpacker=_UNPACK_VERSION,
)
"""Register containing the Rogue software version."""


@dataclass(frozen=True, slots=True)
class VersionRegisters(RegisterGroup):
    """Group of registers providing FPGA and Rogue version information."""

    fpga_version: Register[int] = FPGA_VERSION_REGISTER
    """FPGA version number."""

    fpga_commit_sha: Register[str] = FPGA_COMMIT_SHA_REGISTER
    """Short Git commit SHA of the FPGA firmware."""

    rogue_version: Register[str] = ROGUE_VERSION_REGISTER
    """Version of the Rogue software."""