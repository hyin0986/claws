from datetime import UTC, datetime
from logging import getLogger
from pathlib import Path

import aiofiles

from claws.data._pyrogue_cfgs import AbortDumpCfg
from claws.errors import OutputError

from ._definitions import COMPRESSED_EXTENSION, EXTENSION

_LOG = getLogger(__name__)


def _generate_path(cfg: AbortDumpCfg, timestamp: datetime) -> Path:
    local_timestamp = timestamp.astimezone(cfg.file_timezone)
    formatted_timestamp = local_timestamp.strftime(cfg.file_date_format)

    extension = COMPRESSED_EXTENSION if cfg.file_compressed else EXTENSION

    return cfg.directory / f"{cfg.prefix}_{formatted_timestamp}.{extension}"


class FileOutput:
    __slots__ = ("_cfg",)

    def __init__(self, cfg: AbortDumpCfg) -> None:
        self._cfg: AbortDumpCfg = cfg

    async def open(self) -> None:
        return

    async def write(self, payload: bytes) -> None:
        path = _generate_path(self._cfg, datetime.now(tz=UTC))
        try:
            async with aiofiles.open(path, mode="wb") as file:
                await file.write(payload)
                await file.flush()
        except OSError as err:
            raise OutputError(f"Failed to write to '{path!s}'!") from err

    async def close(self) -> None:
        return
