"""Software and firmware version information."""

from dataclasses import dataclass, field

from claws import __version__ as VERSION


@dataclass(frozen=True, slots=True)
class Versions:
    """FPGA, Rogue, and slow-control software version information."""

    fpga_version: int = 0x0
    """FPGA firmware version as an integer."""

    fpga_commit_sha: str = ""
    """Short Git commit SHA of the FPGA firmware."""

    rogue_version: str = ""
    """Rogue software version."""

    sc_version: str = field(default=VERSION, kw_only=True, repr=True)
    """CLAWS slow-control software version, default :data:`~claws.VERSION`."""
