import logging
from dataclasses import asdict
from pathlib import Path
from typing import TypedDict

import yaml
from pyrogue import BaseVariable as RogueVariable
from pyrogue import Node as RogueNode

from claws.data._pr_node import ArrayLeafNode, EnumLeafNode, LeafNode
from claws.errors import CLAWSBaseError
from claws.io._yaml_data_mapping import CLAWSCSafeDumper

_LOG = logging.getLogger(__name__)


def _parse_array_size_from_type(type_str: str) -> int:
    try:
        return int(type_str.split("(")[-1].strip(")").strip(","))
    except (ValueError, TypeError) as err:
        raise CLAWSBaseError(
            f"Failed to extract size from array variable, got: {type_str}"
        ) from err


def _construct_node(
    var: RogueVariable,
) -> LeafNode | ArrayLeafNode | EnumLeafNode:
    node = LeafNode(
        name=var.name,
        path=var.path,
        description=var.description,
        type=var.typeStr,
        mode=var.mode,
    )
    if var.enum is not None:
        return EnumLeafNode(
            **asdict(node),
            enum_labels=[
                value
                for value in var.enum.values()
                if value not in ["ParentFalse", "ExtDepFalse"]
            ],
        )
    if var.ndType is not None:
        return ArrayLeafNode(
            **asdict(node), size=_parse_array_size_from_type(var.typeStr)
        )
    return node


class Nodes(TypedDict):
    variables: list[LeafNode]
    enums: list[EnumLeafNode]
    arrays: list[ArrayLeafNode]


def discover_device_tree(
    root: RogueNode,
) -> Nodes:
    """Serialize a PyRogue node into a JSON-compatible dictionary."""
    variables = root.variableList
    vars = (
        var for var in variables if var.enum is None and var.ndType is None
    )
    enum_vars = (var for var in variables if var.enum is not None)
    array_vars = (var for var in variables if var.ndType is not None)
    return Nodes(
        variables=[_construct_node(item) for item in vars],
        enums=[_construct_node(item) for item in enum_vars],  # type: ignore
        arrays=[_construct_node(item) for item in array_vars],  # type: ignore
    )


def dump_pyrogue_variables(root: RogueNode, file: Path | None) -> None:
    if file is None:
        return

    nodes = discover_device_tree(root)
    payload = yaml.dump(nodes, Dumper=CLAWSCSafeDumper).encode("utf-8")
    with file.open("wb") as stream:
        stream.write(payload)
