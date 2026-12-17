import base64
import copy
import lzma
from collections.abc import Callable
from dataclasses import fields, is_dataclass
from enum import IntEnum
from typing import Any, Final

import numpy as np
import numpy.typing as npt
import yaml

from claws.data._abort_dump import AbortDump
from claws.data._trigger_cfg import (
    Enabled,
    ThresholdTriggerCfg,
    TimeOverThresholdTriggerCfg,
    TriggerControlCfg,
    TriggerDirection,
)
from claws.data._versions import Versions

from ..data._pr_node import ArrayLeafNode, EnumLeafNode, LeafNode

LZMA_FORMAT: Final[int] = lzma.FORMAT_XZ
_CRC_CHECK: Final[int] = lzma.CHECK_CRC64
_PRESET: Final[int] = 2
_TYPE_TAG_PREFIX: Final[str] = "!claws"


def _type_tag_generator(cls: type) -> str:
    """Generates a custom type tag in the yaml file.

    The type tag consist of:

    .. code::

        "!diamond.[type name of cls]"

    Parameters
    ----------
    cls : Type
        type to be dumped

    Returns
    -------
    str
        diamond specific type tag.
    """
    return f"{_TYPE_TAG_PREFIX}.{cls.__name__}"


def _represent_numpy_array(
    dumper: "CLAWSCSafeDumper", data: npt.NDArray[np.generic]
) -> yaml.MappingNode:
    """Represents numpy NDArray as yaml entry.

    - shape: matrix dimension
    - dtype: how to binary format, ie small endian, primitive type and word size
    - data: data in base64

    Parameters
    ----------
    dumper : Dumper
        yaml dumper interface/handle
    data : npt.NDArray
        data to be dumped.

    Returns
    -------
    yaml.MappingNode
        the representation in abstract yaml DOM.
    """
    binary_data = base64.b64encode(data.tobytes()).decode("ascii")
    metadata = {
        "shape": ",".join(map(str, data.shape)),
        "dtype": data.dtype.str,
        "data": binary_data,
    }
    return dumper.represent_mapping(_type_tag_generator(type(data)), metadata)


def _construct_numpy_array(
    loader: "CLAWSCSafeLoader", node: yaml.Node
) -> npt.NDArray[np.generic]:
    """Defines how the numpy array is constructed from a yaml entry.

    Parameters
    ----------
    loader : Loader
        yaml loader interface/handle
    node : yaml.MappingNode
        the representation in abstract yaml DOM, containing numpy array.

    Returns
    -------
    npt.NDArray
        reconstructed numpy array
    """
    assert isinstance(node, yaml.MappingNode)
    metadata = loader.construct_mapping(node)
    shape = [int(elem) for elem in metadata["shape"].split(",")]
    dtype = np.dtype(metadata["dtype"])
    binary_data: bytes = base64.b64decode(metadata["data"])
    return np.frombuffer(binary_data, dtype=dtype).reshape(shape)


def _represent_int_enum(
    dumper: "CLAWSCSafeDumper", data: IntEnum
) -> yaml.ScalarNode:
    return dumper.represent_scalar(
        _type_tag_generator(type(data)),
        str(data.value),
    )


def _construct_int_enum(
    cls: type[IntEnum],
) -> Callable[["CLAWSCSafeLoader", yaml.Node], IntEnum]:

    def constructor(loader: "CLAWSCSafeLoader", node: yaml.Node) -> IntEnum:
        assert isinstance(node, yaml.ScalarNode)
        value = loader.construct_scalar(node)
        return cls(int(value))

    return constructor


def _represent_dataclass(
    dumper: "CLAWSCSafeDumper", data: Any
) -> yaml.MappingNode:
    """Defines how to dump a dataclass object.

    Parameters
    ----------
    dumper : Dumper
        yaml dumper interface/handle
    data : Any
        Must be an instance of dataclass!

    Returns
    -------
    yaml.MappingNode
        the representation in abstract yaml DOM.
    """
    assert is_dataclass(data)
    field_dict = {
        field.name: getattr(data, field.name) for field in fields(data)
    }
    return dumper.represent_mapping(
        _type_tag_generator(type(data)), field_dict
    )


def _construct_dataclass(
    cls: type,
) -> Callable[["CLAWSCSafeLoader", yaml.Node], Any]:
    """Returns a function that dumps reconstructs the dataclass from yaml.

    Parameters
    ----------
    cls : Type
        Type to be reconstructed.

    Returns
    -------
    Callable[[Loader, yaml.MappingNode], Any]
        function constructing the given cls based on the yaml entry.
    """
    assert is_dataclass(cls)

    def constructor(loader: "CLAWSCSafeLoader", node: yaml.Node) -> Any:
        assert isinstance(node, yaml.MappingNode)
        data = loader.construct_mapping(node)
        for field in fields(cls):
            data[field.name] = data.get(field.name)
        return cls(**data)  # type: ignore

    return constructor


REPRESENTER_MAP: Final[
    dict[type, Callable[["CLAWSCSafeDumper", Any], yaml.Node]]
] = {
    np.ndarray: _represent_numpy_array,
    LeafNode: _represent_dataclass,
    ArrayLeafNode: _represent_dataclass,
    EnumLeafNode: _represent_dataclass,
    TriggerControlCfg: _represent_dataclass,
    ThresholdTriggerCfg: _represent_dataclass,
    TimeOverThresholdTriggerCfg: _represent_dataclass,
    AbortDump: _represent_dataclass,
    Enabled: _represent_int_enum,
    TriggerDirection: _represent_int_enum,
    Versions: _represent_dataclass,
}
"""Mapping custom yaml representation based on the type."""

CONSTRUCTOR_MAP: Final[
    dict[type, Callable[["CLAWSCSafeLoader", yaml.Node], Any]]
] = {
    np.ndarray: _construct_numpy_array,
    LeafNode: _construct_dataclass(LeafNode),
    ArrayLeafNode: _construct_dataclass(ArrayLeafNode),
    EnumLeafNode: _construct_dataclass(EnumLeafNode),
    TriggerControlCfg: _construct_dataclass(TriggerControlCfg),
    ThresholdTriggerCfg: _construct_dataclass(ThresholdTriggerCfg),
    TimeOverThresholdTriggerCfg: _construct_dataclass(
        TimeOverThresholdTriggerCfg
    ),
    AbortDump: _construct_dataclass(AbortDump),
    Enabled: _construct_int_enum(Enabled),
    TriggerDirection: _construct_int_enum(TriggerDirection),
    Versions: _construct_dataclass(Versions),
}
"""Mapping custom yaml construction based on the given type."""


def _register_representer(dumper: type["CLAWSCSafeDumper"]) -> None:
    """helper function to register the dumpers"""
    for data_type, rep in REPRESENTER_MAP.items():
        dumper.add_representer(data_type, rep)


def _register_constructor(loader: type["CLAWSCSafeLoader"]) -> None:
    """helper function to construct diamond types from yaml"""
    for data_type, constructor in CONSTRUCTOR_MAP.items():
        loader.add_constructor(_type_tag_generator(data_type), constructor)


class CLAWSCSafeLoader(yaml.CSafeLoader):
    yaml_constructors = copy.deepcopy(yaml.CSafeLoader.yaml_constructors)


_register_constructor(CLAWSCSafeLoader)


class CLAWSCSafeDumper(yaml.CSafeDumper):
    yaml_representers = copy.deepcopy(yaml.CSafeDumper.yaml_representers)


_register_representer(CLAWSCSafeDumper)
