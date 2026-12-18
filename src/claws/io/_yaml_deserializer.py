"""YAML deserialization for abort dump payloads.

Supports optionally decompressing XZ-compressed payloads before reconstructing
CLAWS data types from YAML.
"""

import lzma

import yaml

from claws.data._abort_dump import AbortDump
from claws.errors import SerializerError

from ._definitions import LZMA_FORMAT
from ._yaml_data_mapping import CLAWSCSafeLoader


class YAMLDeserializer:
    """Deserialize abort dump payloads from YAML."""

    __slots__ = ("_compressed",)

    def __init__(self, compressed: bool = True) -> None:
        """Initialize the YAML deserializer.

        Parameters
        ----------
        compressed : bool, default=True
            Whether input payloads are expected to be XZ-compressed.
        """
        self._compressed: bool = compressed

    def deserialize(self, payload: bytes) -> AbortDump:
        """Deserialize a payload into an abort dump.

        If compression is enabled, the payload is first decompressed using
        the configured XZ format. The resulting YAML content is then loaded
        using the CLAWS-specific safe YAML loader.

        Parameters
        ----------
        payload : bytes
            Serialized abort dump payload, optionally XZ-compressed.

        Returns
        -------
        AbortDump
            Reconstructed abort dump.

        Raises
        ------
        SerializerError
            If decompression fails, YAML deserialization fails, or the
            resulting object is not an ``AbortDump`` instance.
        """
        if self._compressed:
            try:
                payload = lzma.decompress(payload, format=LZMA_FORMAT)
            except lzma.LZMAError as err:
                raise SerializerError(
                    "Failed to decompress YAML content!"
                ) from err

        try:
            dump = yaml.load(payload, Loader=CLAWSCSafeLoader)
        except yaml.YAMLError as err:
            raise SerializerError(
                "Failed to convert YAML content to abort dump!"
            ) from err

        if not isinstance(dump, AbortDump):
            raise SerializerError(
                "YAML content does not contain an AbortDump!"
            )

        return dump
