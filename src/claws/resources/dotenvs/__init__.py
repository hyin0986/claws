from importlib.resources import files as pkg_files
from pathlib import Path
from typing import Final

import claws.resources.dotenvs as _dotenv_package

__all__ = ["DEFAULT_DOTENV_PATH"]

_DOTENV_DIR = pkg_files(_dotenv_package)

DEFAULT_DOTENV_PATH: Final[Path] = Path(
    str(_DOTENV_DIR.joinpath("default_cfg.env"))
)
"""Default dotenv configuration path"""
