from dataclasses import dataclass, field

from claws import __version__ as VERSION


@dataclass(frozen=True, slots=True)
class Versions:
    fpga_version: int = 0x0
    """FPGA version as int"""

    fpga_commit_sha: str = ""
    """FPGA short git commit sha"""

    rogue_version: str = ""
    """Rogue version"""

    sc_version: str = field(default=VERSION, kw_only=True, repr=True)
    """Slow control version"""
