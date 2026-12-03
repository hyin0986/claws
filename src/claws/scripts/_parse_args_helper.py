from argparse import ArgumentParser, Namespace
from logging import getLogger
from pathlib import Path
from typing import Final

from claws.definitions import (
    IOC_ABORT_DUMP_DIRECTORY,
    IOC_PREFIX,
    ROGUE_ADC_BASE_PORT,
    ROGUE_DEFAULT_ZMQ_BASE_PORT,
    ROGUE_DEFAULT_ZMQ_HOST,
    ROGUE_DEVICE_HOST,
    ROGUE_MEM_MAP_PORT,
    ROGUE_ROOT_NAME,
    ROGUE_TIMEOUT,
)

_LOG = getLogger(__name__)


class ZMQArgs(Namespace):
    zmq_host: str
    zmq_base_port: int


_ZMQ_DESCRIPTION: Final[str] = """
The ZMQ server distributes the device tree over
[zmq_host]:[zmq_base_port]. The provided data is plain JSON.
A binary protocol is available over
[zmq_host]:[zmq_base_port + 1].
"""


def add_zmq_args(parser: ArgumentParser) -> ArgumentParser:
    group = parser.add_argument_group(
        title="ZMQ", description=_ZMQ_DESCRIPTION
    )
    group.add_argument(
        "--zmq_host",
        type=str,
        default=ROGUE_DEFAULT_ZMQ_HOST,
        help=f"ZMQ host address, default '{ROGUE_DEFAULT_ZMQ_HOST}'.",
    )
    group.add_argument(
        "--zmq_base_port",
        type=int,
        default=ROGUE_DEFAULT_ZMQ_BASE_PORT,
        help=f"ZMQ base port, default JSON: {ROGUE_DEFAULT_ZMQ_BASE_PORT}.",
    )
    return parser


class DeviceArgs(Namespace):
    device_host: str
    device_mem_port: int
    device_adc_base_port: int


_DEVICE_DESCRIPTION: Final[str] = """
The DMA registers are accessed over TCP via [device_host]:[mem_map_port].
The two ADC data streams are available at
[device_host]:[adc_base_port] and [device_host]:[adc_base_port + 2].
"""


def add_device_args(parser: ArgumentParser) -> ArgumentParser:
    group = parser.add_argument_group(
        title="Device", description=_DEVICE_DESCRIPTION
    )
    group.add_argument(
        "--device_host",
        default=ROGUE_DEVICE_HOST,
        help=(f"IP address of the RedPitaya, default '{ROGUE_DEVICE_HOST}'."),
    )
    group.add_argument(
        "--device_mem_port",
        type=int,
        default=ROGUE_MEM_MAP_PORT,
        help=(
            f"AXI register port of RedPitaya, default {ROGUE_MEM_MAP_PORT}."
        ),
    )
    group.add_argument(
        "--device_adc_base_port",
        type=int,
        default=ROGUE_ADC_BASE_PORT,
        help=(
            "AXI stream base port of RedPitaya, "
            f"default {ROGUE_ADC_BASE_PORT}."
        ),
    )
    return parser


class RootArgs(Namespace):
    root_name: str
    root_timeout: float


_ROOT_DESCRIPTION: Final[str] = "Device Tree Configuration"


def add_root_args(parser: ArgumentParser) -> ArgumentParser:
    group = parser.add_argument_group(
        title="Device Tree", description=_ROOT_DESCRIPTION
    )

    group.add_argument(
        "--root_name",
        default=ROGUE_ROOT_NAME,
        type=str,
        help=f"Device tree root node name also used as ZMQ path prefix, default '{ROGUE_ROOT_NAME}'.",
    )
    group.add_argument(
        "--root_timeout",
        default=ROGUE_TIMEOUT,
        type=float,
        help=f"Max. device communication timeout in seconds, default {ROGUE_TIMEOUT:0.02f}.",
    )

    return parser


class IOCArgs(Namespace):
    ioc_prefix: str
    ioc_dump_directory: Path
    ioc_print_pv_names: bool


_IOC_DESCRIPTION = """blabla"""


def _is_write_able_dir(arg) -> Path:
    path = Path(arg)
    test_file = path / ".__delete_me__"

    try:
        with test_file.open("w"):
            ...
    except OSError as err:
        raise TypeError(
            f"Abort dump directory {path!s} is not writeable!"
        ) from err

    test_file.unlink()
    return path


def add_ioc_args(parser: ArgumentParser) -> ArgumentParser:
    group = parser.add_argument_group("IOC", description=_IOC_DESCRIPTION)
    group.add_argument(
        "--ioc_prefix",
        type=str,
        default=IOC_PREFIX,
        help=f"PV prefix, default '{IOC_PREFIX}'!",
    )
    group.add_argument(
        "--ioc_dump_directory",
        type=_is_write_able_dir,
        default=IOC_ABORT_DUMP_DIRECTORY,
        help=(
            "Abort dump directory path, "
            f"default '{IOC_ABORT_DUMP_DIRECTORY!s}'"
        ),
    )
    group.add_argument(
        "--ioc_print_pv_names",
        action="store_true",
        help="if specified, the program will print PV names on start up.",
    )
    return parser
