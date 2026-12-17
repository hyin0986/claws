from dataclasses import dataclass, fields, replace
from typing import Final

from claws.definitions import EPICS_STRING_SIZE

from ._register import Register
from ._unpacker import (
    Access,
    UnpackInt,
    UnpackString,
)

_UNPACK_FPGA_VERIONS = UnpackInt(unsigned=True, bits=32)

_SHORT_COMMIT_SHA = 7
_UNPACK_COMMIT_SHA = UnpackString(size =_SHORT_COMMIT_SHA)
_UNPACK_VERIONS = UnpackString(size =EPICS_STRING_SIZE)

FPGA_VERSION_REGISTER: Register[int] = Register(access = Access.RO, path="Zynq7SoC.AxiSocCore.AxiVersion.FpgaVersion", unpacker=_UNPACK_FPGA_VERIONS)
FPGA_COMMIT_SHA_REGISTER: Register[str] = Register(access = Access.RO, path="Zynq7SoC.AxiSocCore.AxiVersion.GitHashShort", unpacker=_UNPACK_COMMIT_SHA)
ROGUE_VERSION_REGISTER: Register[str] = Register(access = Access.RO, path="RogueVersion", unpacker=_UNPACK_VERIONS)

@dataclass(frozen=True, slots=True)
class VersionRegisters:
    fpga_version: Register[int] = FPGA_VERSION_REGISTER
    """FPGA version as int"""

    fpga_commit_sha: Register[str] = FPGA_COMMIT_SHA_REGISTER
    """FPGA short git commit sha"""

    rogue_version: Register[str] = ROGUE_VERSION_REGISTER
    """Rogue version"""

    @staticmethod
    def with_parent_path(parent: str) -> "VersionRegisters":
        registers = VersionRegisters()

        return VersionRegisters(
            **{
                field.name: replace(
                    register := getattr(registers, field.name),
                    path=f"{parent}.{register.path}"
                    if parent
                    else register.path,
                )
                for field in fields(registers)
            }
        )