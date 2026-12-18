"""Asynchronous file output for abort dump payloads.

Generates timestamped output paths from the abort dump configuration and
writes payloads to disk, optionally using the configured compressed extension.
"""

from datetime import UTC, datetime
from logging import getLogger
from pathlib import Path

import asyncio

from claws.data._pyrogue_cfgs import AbortDumpCfg
from claws.errors import OutputError

from ._definitions import COMPRESSED_EXTENSION, EXTENSION

_LOG = getLogger(__name__)


def _generate_path(cfg: AbortDumpCfg, timestamp: datetime) -> Path:
    """Generate an output path using the configured timestamp format.

    The timestamp is converted to the configured file timezone before
    formatting. The file extension depends on whether compression is enabled.

    Parameters
    ----------
    cfg : AbortDumpCfg
        Configuration defining the output directory, filename prefix,
        timezone, timestamp format, and compression setting.
    timestamp : datetime
        Timestamp used to construct the filename.

    Returns
    -------
    Path
        Generated output file path.
    """
    local_timestamp = timestamp.astimezone(cfg.file_timezone)
    formatted_timestamp = local_timestamp.strftime(cfg.file_date_format)

    extension = COMPRESSED_EXTENSION if cfg.file_compressed else EXTENSION

    return cfg.directory / f"{cfg.prefix}_{formatted_timestamp}.{extension}"


class FileOutput:
    """Write abort dump payloads to timestamped files asynchronously.

    The output directory must be validated during configuration initialization.
    """

    __slots__ = ("_cfg",)

    def __init__(self, cfg: AbortDumpCfg) -> None:
        """Initialize the file output.

        Parameters
        ----------
        cfg : AbortDumpCfg
            Configuration specifying the output directory and filename format.
        """
        self._cfg: AbortDumpCfg = cfg

    async def open(self) -> None:
        """Initialize the output.

        This implementation does not require any resources to be opened
        before writing.
        """
        return

    async def write(self, payload: bytes) -> None:
        """Write a payload to a timestamped file.

        The filename is generated using the current UTC time, converted to
        the configured file timezone. The payload is written in binary mode.

        Parameters
        ----------
        payload : bytes
            Data to write to the output file.

        Raises
        ------
        OutputError
            If the file cannot be opened or written.
        """
        path = _generate_path(self._cfg, datetime.now(tz=UTC))

        try:
            await asyncio.to_thread(path.write_bytes, payload)
        except OSError as err:
            raise OutputError(f"Failed to write to '{path!s}'!") from err

    async def close(self) -> None:
        """Close the output.

        This implementation does not retain resources between write calls.
        """
        return