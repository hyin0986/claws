"""Logger setup"""

import logging
import logging.handlers
from pathlib import Path
from typing import Final

_WEEK_OF_LOGS: Final[int] = 7


def setup_logger(
    log_file: Path | None,
    log_level: int | str = logging.DEBUG,
    backup_count_days: int = _WEEK_OF_LOGS,
) -> None:
    """Configure the root logger with console and optional rotating file output.

    The file handler rotates the log file at midnight and retains the specified
    number of previous log files. Older rotated files are automatically
    deleted when the backup limit is exceeded.

    Parameters
    ----------
    log_file : Path or None
        Path to the log file. If None, logging to a file is disabled.
    log_level : int or str, default=logging.DEBUG
        Minimum logging level for the root logger and its handlers.
    backup_count_days : int, default=_WEEK_OF_LOGS
        Maximum number of rotated log files to retain. The active log file
        is not included in this count.
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    handlers: list[logging.Handler] = []

    if log_file is not None:
        handlers.append(
            logging.handlers.TimedRotatingFileHandler(
                str(log_file),
                when="midnight",
                encoding="utf8",
                backupCount=backup_count_days,
                delay=True,
            )
        )

    handlers.append(logging.StreamHandler())

    log_format = logging.Formatter(
        fmt="[%(asctime)s] [%(levelname)s] %(name)s: %(message)s "
        "(%(filename)s:%(lineno)d)",
        datefmt="%Y-%m-%d-%H:%M:%S",
    )

    for handler in handlers:
        handler.setFormatter(log_format)
        handler.setLevel(log_level)
        root_logger.addHandler(handler)
