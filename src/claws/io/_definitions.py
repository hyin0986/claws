import lzma
from typing import Final

LZMA_FORMAT: Final[int] = lzma.FORMAT_XZ
CRC_CHECK: Final[int] = lzma.CHECK_CRC64
PRESET: Final[int] = 2

EXTENSION: Final[str] = "yaml"
COMPRESSED_EXTENSION: Final[str] = f"{EXTENSION}.xz_crc64"
