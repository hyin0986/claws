import lzma

import yaml

from claws.data._abort_dump import AbortDump
from claws.data._yaml_serialization import CLAWSCSafeLoader
from claws.errors import SerializerError

from ._definitions import LZMA_FORMAT


class YAMLDeserializer:
    __slots__ = ["_compressed"]

    def __init__(self, compressed: bool = True):
        self._compressed: bool = compressed

    def deserialize(self, payload: bytes) -> AbortDump:
        if self._compressed:
            try:
                payload = lzma.decompress(payload, format=LZMA_FORMAT)
            except lzma.LZMAError as err:
                raise SerializerError(
                    "Failed to decompress YAML content!"
                ) from err

        try:
            return yaml.load(payload, Loader=CLAWSCSafeLoader)
        except yaml.YAMLError as err:
            raise SerializerError(
                "Failed to convert YAML content to abort dump!"
            ) from err
