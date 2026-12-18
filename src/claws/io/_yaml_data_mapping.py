"""YAML serialization support for CLAWS data types.

Defines custom YAML representers and constructors for NumPy arrays,
dataclasses, and integer enums. Provides safe loader and dumper classes
with support for CLAWS-specific YAML type tags.
"""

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
from claws.data._pr_node import ArrayLeafNode, EnumLeafNode, LeafNode
from claws.data._versions import Versions

from ._definitions import TYPE_TAG_PREFIX


def _type_tag_generator(cls: type) -> str:
    """Generate a CLAWS-specific YAML type tag.

    The tag contains the module and qualified class name.

    Examples
    --------
    ``!claws.claws.data._abort_dump.AbortDump``
    """
    return f"{TYPE_TAG_PREFIX}.{cls.__module__}.{cls.__qualname__}"


def _represent_numpy_array(
    dumper: "CLAWSCSafeDumper", data: npt.NDArray[np.generic]
) -> yaml.MappingNode:
    """Represent a NumPy array as a YAML mapping.

    The mapping contains the array shape, dtype, and base64-encoded binary
    data.

    Parameters
    ----------
    dumper : CLAWSCSafeDumper
        YAML dumper used to create the mapping node.
    data : npt.NDArray[np.generic]
        NumPy array to represent.

    Returns
    -------
    yaml.MappingNode
        YAML mapping node containing the array metadata and data.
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
    """Construct a NumPy array from a YAML mapping.

    Parameters
    ----------
    loader : CLAWSCSafeLoader
        YAML loader used to construct the mapping.
    node : yaml.Node
        YAML mapping node containing the array metadata and data.

    Returns
    -------
    npt.NDArray[np.generic]
        Reconstructed NumPy array.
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
    """Represent an integer enum as a YAML scalar.

    Parameters
    ----------
    dumper : CLAWSCSafeDumper
        YAML dumper used to create the scalar node.
    data : IntEnum
        Enum value to represent.

    Returns
    -------
    yaml.ScalarNode
        YAML scalar node containing the integer enum value.
    """
    return dumper.represent_scalar(
        _type_tag_generator(type(data)),
        str(data.value),
    )


def _construct_int_enum(
    cls: type[IntEnum],
) -> Callable[["CLAWSCSafeLoader", yaml.Node], IntEnum]:
    """Create a YAML constructor for an integer enum type.

    Parameters
    ----------
    cls : type[IntEnum]
        Enum class to reconstruct.

    Returns
    -------
    Callable[[CLAWSCSafeLoader, yaml.Node], IntEnum]
        Constructor that converts a YAML scalar into an instance of ``cls``.
    """

    def constructor(loader: "CLAWSCSafeLoader", node: yaml.Node) -> IntEnum:
        """Construct an integer enum from a YAML scalar.

        Parameters
        ----------
        loader : CLAWSCSafeLoader
            YAML loader used to construct the scalar.
        node : yaml.Node
            YAML scalar node containing the enum value.

        Returns
        -------
        IntEnum
            Reconstructed enum instance.
        """
        assert isinstance(node, yaml.ScalarNode)
        value = loader.construct_scalar(node)
        return cls(int(value))

    return constructor


def _represent_dataclass(
    dumper: "CLAWSCSafeDumper", data: Any
) -> yaml.MappingNode:
    """Represent a dataclass instance as a YAML mapping.

    Each dataclass field is represented by its name and corresponding value.

    Parameters
    ----------
    dumper : CLAWSCSafeDumper
        YAML dumper used to create the mapping node.
    data : Any
        Dataclass instance to represent.

    Returns
    -------
    yaml.MappingNode
        YAML mapping node containing the dataclass fields.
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
    """Create a YAML constructor for a dataclass type.

    Parameters
    ----------
    cls : type
        Dataclass type to reconstruct.

    Returns
    -------
    Callable[[CLAWSCSafeLoader, yaml.Node], Any]
        Constructor that creates an instance of ``cls`` from a YAML mapping.
    """
    assert is_dataclass(cls)

    def constructor(loader: "CLAWSCSafeLoader", node: yaml.Node) -> Any:
        """Construct a dataclass instance from a YAML mapping.

        Parameters
        ----------
        loader : CLAWSCSafeLoader
            YAML loader used to construct the mapping.
        node : yaml.Node
            YAML mapping node containing the dataclass fields.

        Returns
        -------
        Any
            Reconstructed dataclass instance.
        """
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
"""Mapping of Python types to their YAML representer functions."""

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
"""Mapping of Python types to their YAML constructor functions."""


def _register_representer(dumper: type["CLAWSCSafeDumper"]) -> None:
    """Register CLAWS-specific YAML representers.

    Parameters
    ----------
    dumper : type[CLAWSCSafeDumper]
        Dumper class on which to register the representers.
    """
    for data_type, rep in REPRESENTER_MAP.items():
        dumper.add_representer(data_type, rep)


def _register_constructor(loader: type["CLAWSCSafeLoader"]) -> None:
    """Register CLAWS-specific YAML constructors.

    Parameters
    ----------
    loader : type[CLAWSCSafeLoader]
        Loader class on which to register the constructors.
    """
    for data_type, constructor in CONSTRUCTOR_MAP.items():
        loader.add_constructor(_type_tag_generator(data_type), constructor)


class CLAWSCSafeLoader(yaml.CSafeLoader):
    """Safe YAML loader supporting CLAWS-specific data types.

    Uses custom constructors to reconstruct registered NumPy arrays,
    dataclasses, and integer enums.
    """

    yaml_constructors = copy.deepcopy(yaml.CSafeLoader.yaml_constructors)


_register_constructor(CLAWSCSafeLoader)


class CLAWSCSafeDumper(yaml.CSafeDumper):
    """Safe YAML dumper supporting CLAWS-specific data types.

    Uses custom representers to serialize registered NumPy arrays,
    dataclasses, and integer enums.
    """

    yaml_representers = copy.deepcopy(yaml.CSafeDumper.yaml_representers)


_register_representer(CLAWSCSafeDumper)
