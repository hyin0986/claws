from argparse import ArgumentParser, Namespace
from datetime import datetime
from logging import getLogger
from pathlib import Path
from typing import Final
from zoneinfo import ZoneInfo

from claws.definitions import (
    DEVICE_ADCS,
    DUMP_DIRECTORY,
    DUMP_FILE_COMPRESSED,
    DUMP_FILE_DATE_FORMAT,
    DUMP_FILE_TIMEZONE,
    DUMP_PREFIX,
    IOC_PREFIX,
    IOC_PRINT_PV_NAMES,
    ROGUE_ADC_BASE_PORT,
    ROGUE_DEFAULT_ZMQ_BASE_PORT,
    ROGUE_DEFAULT_ZMQ_HOST,
    ROGUE_DEVICE_HOST,
    ROGUE_MEM_MAP_PORT,
    ROGUE_ROOT_NAME,
    ROGUE_TIMEOUT,
    validate_bool,
    validate_dump_path,
    validate_filename_date_format,
    validate_timezone,
)

_LOG = getLogger(__name__)


class ZMQArgs(Namespace):
    zmq_host: str
    zmq_base_port: int


_ZMQ_DESCRIPTION: Final[str] = """
Connection settings for the Rogue ZMQ server.

The server provides the device tree through two TCP endpoints:
  - JSON protocol:   [zmq_host]:[zmq_base_port]
  - Binary protocol: [zmq_host]:[zmq_base_port + 1]
"""


def add_zmq_args(parser: ArgumentParser) -> ArgumentParser:
    group = parser.add_argument_group(
        title="ZMQ", description=_ZMQ_DESCRIPTION
    )
    group.add_argument(
        "--zmq_host",
        type=str,
        default=ROGUE_DEFAULT_ZMQ_HOST,
        help=f"Hostname or IP address of the ZMQ server (default: {ROGUE_DEFAULT_ZMQ_HOST}).",
    )
    group.add_argument(
        "--zmq_base_port",
        type=int,
        default=ROGUE_DEFAULT_ZMQ_BASE_PORT,
        help=f"TCP port for the JSON endpoint; the binary endpoint uses the next port (default: {ROGUE_DEFAULT_ZMQ_BASE_PORT}).",
    )
    return parser


class DeviceArgs(Namespace):
    device_host: str
    device_mem_port: int
    device_adc_base_port: int


_DEVICE_DESCRIPTION: Final[
    str
] = f"""Connection settings for the Red Pitaya device.

DMA registers are accessed through the AXI memory-mapped TCP interface.
The {DEVICE_ADCS} ADC data streams are accessed through separate AXI stream
TCP interfaces.
"""


def add_device_args(parser: ArgumentParser) -> ArgumentParser:
    group = parser.add_argument_group(
        title="Device", description=_DEVICE_DESCRIPTION
    )
    group.add_argument(
        "--device_host",
        type=str,
        default=ROGUE_DEVICE_HOST,
        help=f"Hostname or IP address of the Red Pitaya (default: {ROGUE_DEVICE_HOST}).",
    )
    group.add_argument(
        "--device_mem_port",
        type=int,
        default=ROGUE_MEM_MAP_PORT,
        help=f"TCP port for AXI memory-mapped register access (default: {ROGUE_MEM_MAP_PORT}).",
    )
    group.add_argument(
        "--device_adc_base_port",
        type=int,
        default=ROGUE_ADC_BASE_PORT,
        help=f"Base TCP port for the ADC streams; the second stream uses the port at base + 2 (default: {ROGUE_ADC_BASE_PORT}).",
    )
    return parser


class RootArgs(Namespace):
    root_name: str
    root_timeout: float


_ROOT_DESCRIPTION: Final[str] = """
Configuration of the Rogue device tree root node and communication timeout.
"""


def add_root_args(parser: ArgumentParser) -> ArgumentParser:
    group = parser.add_argument_group(
        title="Device Tree", description=_ROOT_DESCRIPTION
    )

    group.add_argument(
        "--root_name",
        type=str,
        default=ROGUE_ROOT_NAME,
        help=f"Name of the device tree root node, also used as the ZMQ path prefix (default: '{ROGUE_ROOT_NAME}').",
    )
    group.add_argument(
        "--root_timeout",
        type=float,
        default=ROGUE_TIMEOUT,
        help=f"Maximum time in seconds to wait for a device communication response (default: {ROGUE_TIMEOUT:.2f}).",
    )

    return parser


class IOCArgs(Namespace):
    ioc_prefix: str
    ioc_dump_directory: Path
    ioc_print_pv_names: bool


_IOC_DESCRIPTION = """
Configuration of the EPICS SoftIOC, including its PV namespace and startup output.
"""


def add_ioc_args(parser: ArgumentParser) -> ArgumentParser:
    group = parser.add_argument_group(
        title="IOC", description=_IOC_DESCRIPTION
    )
    group.add_argument(
        "--ioc_prefix",
        type=str,
        default=IOC_PREFIX,
        help=f"Prefix applied to all EPICS process variable names (default: '{IOC_PREFIX}').",
    )
    group.add_argument(
        "--ioc_print_pv_names",
        type=validate_bool,
        default=IOC_PRINT_PV_NAMES,
        help=f"Print all registered EPICS PV names during IOC startup (default: {IOC_PRINT_PV_NAMES}).",
    )
    return parser


class AbortDumpArgs(Namespace):
    dump_prefix: str
    dump_file_date_format: str
    dump_directory: Path
    dump_file_timezone: ZoneInfo
    dump_compressed: bool


_FILE_EXTENSION = "yaml.xz_crc64" if DUMP_FILE_COMPRESSED else "yaml"

_ABORT_DUMP_DESCRIPTION: Final[str] = f"""
Configuration of the beam abort dump files.

Each dump is written as a YAML file containing the abort data.
The filename consists of the configured prefix, a timestamp, and the
file extension. Compression uses XZ with CRC64 when enabled.

Example filename:
  {DUMP_PREFIX}_{datetime.now(tz=DUMP_FILE_TIMEZONE).strftime(DUMP_FILE_DATE_FORMAT)}.{_FILE_EXTENSION}

Default output directory: {DUMP_DIRECTORY}
"""


def add_abort_dump_args(parser: ArgumentParser) -> ArgumentParser:
    group = parser.add_argument_group(
        title="Abort Dump", description=_ABORT_DUMP_DESCRIPTION
    )

    group.add_argument(
        "--dump_prefix",
        type=str,
        default=DUMP_PREFIX,
        help=(
            "Prefix used for generated dump filenames "
            f"(default: '{DUMP_PREFIX}')."
        ),
    )
    group.add_argument(
        "--dump_directory",
        type=validate_dump_path,
        default=DUMP_DIRECTORY,
        help=(
            "Directory in which abort dump files are stored "
            f"(default: '{DUMP_DIRECTORY}')."
        ),
    )
    group.add_argument(
        "--dump_file_date_format",
        type=validate_filename_date_format,
        default=DUMP_FILE_DATE_FORMAT,
        help=(
            "strftime format used to generate the timestamp in dump "
            "filenames (default: "
            f"'{DUMP_FILE_DATE_FORMAT.replace('%', '%%')}')."
        ),
    )
    group.add_argument(
        "--dump_file_timezone",
        type=validate_timezone,
        default=str(DUMP_FILE_TIMEZONE),
        help=(
            "Timezone used when generating timestamps in dump filenames "
            f"(default: '{DUMP_FILE_TIMEZONE}')."
        ),
    )
    group.add_argument(
        "--dump_compressed",
        type=validate_bool,
        default=DUMP_FILE_COMPRESSED,
        help=(
            "Compress dump files using XZ with CRC64 integrity checking "
            f"(default: {DUMP_FILE_COMPRESSED})."
        ),
    )

    return parser
