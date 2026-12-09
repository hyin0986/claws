import lzma

import yaml

from claws.data._abort_dump import AbortDump
from claws.data._yaml_serialization import CLAWSCSafeDumper
from claws.errors import SerializerError

from ._definitions import CRC_CHECK, LZMA_FORMAT, PRESET


class YAMLSerializer:
    __slots__ = ["_compress"]

    def __init__(self, compress: bool = True):
        self._compress: bool = compress

    def serialize(self, dump: AbortDump) -> bytes:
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
                payload, format=LZMA_FORMAT, check=CRC_CHECK, preset=PRESET
            )
        except lzma.LZMAError as err:
            raise SerializerError("Failed to compress yaml content!") from err
