from pathlib import Path
from types import TracebackType
from typing import Self

from claws.data._abort_dump import AbortDump
from claws.data._pyrogue_cfgs import AbortDumpCfg
from claws.errors import IOError

from ._definitions import COMPRESSED_EXTENSION, EXTENSION
from ._file_input import FileInput
from ._file_output import FileOutput
from ._protocols import (
    DeserializerProtocol,
    InputProtocol,
    OutputProtocol,
    SerializerProtocol,
)
from ._yaml_deserializer import YAMLDeserializer
from ._yaml_serializer import YAMLSerializer

__all__ = [
    "COMPRESSED_EXTENSION",
    "EXTENSION",
    "DeserializerProtocol",
    "FileInput",
    "FileOutput",
    "InputProtocol",
    "Output",
    "OutputProtocol",
    "SerializerProtocol",
    "YAMLDeserializer",
    "YAMLSerializer",
    "read_compressed_yaml_file",
]


class Output:
    def __init__(
        self, serializer: SerializerProtocol, output: OutputProtocol
    ) -> None:
        self._serializer = serializer
        self._output = output

    async def open(self) -> None:
        await self._output.close()
        await self._output.open()

    async def close(self) -> None:
        await self._output.close()

    async def write(self, dump: AbortDump) -> None:
        payload = self._serializer.serialize(dump)
        await self._output.write(payload)

    async def __aenter__(self) -> Self:
        await self.open()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.close()

    @staticmethod
    def with_abort_dump_cfg(cfg: AbortDumpCfg) -> "Output":
        return Output(
            serializer=YAMLSerializer(compress=cfg.file_compressed),
            output=FileOutput(cfg=cfg),
        )


def read_compressed_yaml_file(
    path: Path, compressed: bool | None = None
) -> AbortDump:
    if compressed is None:
        is_uncompressed = str(path).endswith(EXTENSION)
        is_compressed = str(path).endswith(COMPRESSED_EXTENSION)
        if not (is_compressed or is_uncompressed):
            raise IOError(
                f"Can not determine compression from file extension: '{path!s}'!"
            )
        compressed = is_compressed

    with path.open("rb") as file:
        payload = file.read()
        return YAMLDeserializer(compressed).deserialize(payload)
