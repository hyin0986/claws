"""YAML serialization for abort dumps.

Serializes CLAWS abort dump objects into YAML and optionally compresses
the resulting payload using the XZ format.
"""

import lzma

import yaml

from claws.data._abort_dump import AbortDump
from claws.errors import SerializerError

from ._definitions import CRC_CHECK, LZMA_FORMAT, PRESET
from ._yaml_data_mapping import CLAWSCSafeDumper


class YAMLSerializer:
    """Serialize abort dumps into YAML payloads."""

    __slots__ = ("_compress",)

    def __init__(self, compress: bool = True) -> None:
        """Initialize the YAML serializer.

        Parameters
        ----------
        compress : bool, default=True
            Whether to compress the serialized YAML using XZ.
        """
        self._compress: bool = compress

    def serialize(self, dump: AbortDump) -> bytes:
        """Serialize an abort dump into bytes.

        The abort dump is first converted into YAML. If compression is
        enabled, the YAML payload is compressed using the configured XZ
        format, integrity check, and compression preset.

        Parameters
        ----------
        dump : AbortDump
            Abort dump to serialize.

        Returns
        -------
        bytes
            Serialized YAML payload, optionally XZ-compressed.

        Raises
        ------
        SerializerError
            If YAML serialization or compression fails.
        """
        try:
            payload = yaml.dump(dump, Dumper=CLAWSCSafeDumper).encode("utf-8")
        except yaml.YAMLError as err:
            raise SerializerError(
                "Failed to convert abort dump to YAML!"
            ) from err

        if not self._compress:
            return payload

        try:
            return lzma.compress(
                payload,
                format=LZMA_FORMAT,
                check=CRC_CHECK,
                preset=PRESET,
            )
        except lzma.LZMAError as err:
            raise SerializerError("Failed to compress YAML content!") from err
