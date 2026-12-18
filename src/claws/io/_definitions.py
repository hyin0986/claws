"""Constants for YAML serialization and abort dump file naming.

Defines the XZ compression settings and filename extensions used by the
abort dump serializer and file output.
"""

import lzma
from typing import Final


LZMA_FORMAT: Final[int] = lzma.FORMAT_XZ
"""XZ container format."""

CRC_CHECK: Final[int] = lzma.CHECK_CRC64
"""CRC64 integrity check for XZ compression."""

PRESET: Final[int] = 2
"""XZ compression preset."""

EXTENSION: Final[str] = "yaml"
"""File extension for uncompressed YAML dumps."""

COMPRESSED_EXTENSION: Final[str] = f"{EXTENSION}.xz_crc64"
"""File extension for CRC64-checked XZ-compressed YAML dumps."""

TYPE_TAG_PREFIX: Final[str] = "!claws"
"""Prefix used for CLAWS-specific YAML type tags."""
