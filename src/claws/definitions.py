import tempfile
from datetime import UTC, datetime, timedelta
from enum import IntEnum, unique
from os import getenv
from pathlib import Path
from typing import Literal, TypeAlias, get_args
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv

from claws.resources import DEFAULT_DOTENV_PATH
from claws.tools import FloatEnum

load_dotenv(DEFAULT_DOTENV_PATH, override=False)

###############################################################################
# validation
###############################################################################

_TrueLiteral: TypeAlias = Literal["1", "true"]
_FalseLiteral: TypeAlias = Literal["0", "false"]


def validate_time_delta(arg: str) -> timedelta:
    return timedelta(seconds=int(arg))


def validate_bool(text: _TrueLiteral | _FalseLiteral | str) -> bool:
    cleaned = text.strip().lower()
    if cleaned in get_args(_TrueLiteral):
        return True
    if cleaned in get_args(_FalseLiteral):
        return False
    raise ValueError(f"Invalid boolean value: {text!r}")


def validate_filename_date_format(fmt: str) -> str:
    if "%" not in fmt:
        raise ValueError(
            f"Date format {fmt!r} must contain at least one '%' directive"
        )
    if any(bad in fmt for bad in ("/", "\\", ":", "\0")):
        raise ValueError(
            f"Date format {fmt!r} contains unsafe filename characters"
        )
    try:
        sample = datetime(2026, 12, 6, 15, 30, 0, 123456, tzinfo=UTC)
        datetime.strptime(sample.strftime(fmt), fmt)
    except ValueError as exc:
        raise ValueError(f"Invalid date format {fmt!r}: {exc}") from exc
    return fmt


def validate_timezone(tz_name: str) -> ZoneInfo:
    if not tz_name or not tz_name.strip():
        raise ValueError("Timezone name cannot be empty")
    try:
        return ZoneInfo(tz_name.strip())
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(f"Invalid timezone: {tz_name!r}") from exc


def validate_dump_path(arg: str) -> Path:
    path = Path(arg)
    if not path.exists():
        raise ValueError(f"{arg!r} does not exist!")
    if not path.is_dir():
        raise ValueError(f"{arg!r} is not a directory!")

    try:
        with tempfile.TemporaryFile(dir=path):
            pass
    except OSError as err:
        raise ValueError(f"{arg!r} is not writeable!") from err

    return path


###############################################################################
# Device Settings
###############################################################################
DEVICE_ADCS = int(getenv("DEVICE_ADCS", "2"))
DEVICE_MEM_MAP_OFFSET = int(getenv("DEVICE_MEM_MAP_OFFSET", "0x40000000"), 0)
DEVICE_MAX_BUFFER_SIZE = int(getenv("DEVICE_MAX_BUFFER_SIZE", "0x4000"), 0)
DEVICE_SAMPLE_RATE_HZ = int(getenv("DEVICE_SAMPLE_RATE_HZ", "125000000"))

###############################################################################
# ROGUE ZQM, Streaming Ports and Hosts
###############################################################################
ROGUE_MEM_MAP_PORT = int(getenv("ROGUE_MEM_MAP_PORT", "9000"), 0)
ROGUE_ADC_BASE_PORT = int(getenv("ROGUE_ADC_BASE_PORT", "10000"), 0)
ROGUE_DEVICE_HOST = getenv("ROGUE_DEVICE_HOST", "10.0.123.100")
ROGUE_DEFAULT_ZMQ_BASE_PORT = int(
    getenv("ROGUE_DEFAULT_ZMQ_BASE_PORT", "9099"), 0
)
ROGUE_DEFAULT_ZMQ_HOST = getenv("ROGUE_DEFAULT_ZMQ_HOST", "0.0.0.0")
ROGUE_ROOT_NAME = getenv("ROGUE_ROOT_NAME", "claws")
ROGUE_TIMEOUT = float(getenv("ROGUE_TIMEOUT", "1.0"))


def get_adc_stream_ports(
    base_port: int = ROGUE_ADC_BASE_PORT, adcs: int = DEVICE_ADCS
) -> dict[int, int]:
    return {adc: base_port + 2 * adc for adc in range(adcs)}


###############################################################################
# ZMQ Client REQ and SUB Configuration
###############################################################################
ZMQ_CLIENT_MAX_CONSECUTIVE_FAILURES = int(
    getenv("ZMQ_CLIENT_MAX_CONSECUTIVE_FAILURES", "5")
)
ZMQ_SUB_LIVE_TICK_TIMEOUT = timedelta(
    seconds=float(getenv("ZMQ_SUB_LIVE_TICK_TIMEOUT", "5.0"))
)

###############################################################################
# IOC
###############################################################################
IOC_PREFIX = getenv("IOC_PREFIX", "CLAWS")
IOC_PRINT_PV_NAMES = validate_bool(getenv("IOC_PRINT_PV_NAMES", "true"))

###############################################################################
# Abort Dump
###############################################################################
DUMP_PREFIX = getenv("DUMP_PREFIX", "claws")
DUMP_DIRECTORY = validate_dump_path(
    getenv("IOC_ABORT_DUMP_DIRECTORY", str(Path.home() / "dump"))
)

DUMP_FILE_DATE_FORMAT = validate_filename_date_format(
    getenv("DUMP_FILE_DATE_FORMAT", "%Y-%m-%dT%H-%M-%S.%f%z")
)
DUMP_FILE_TIMEZONE = validate_timezone(
    getenv("DUMP_FILE_TIMEZONE", "Asia/Tokyo")
)
DUMP_FILE_COMPRESSED = validate_bool(getenv("DUMP_FILE_COMPRESSED", "true"))


###############################################################################
# FSM state and request enum definitions
###############################################################################
@unique
class StateEnum(IntEnum):
    """Enumeration of the possible FSM states."""

    IDLE = 0
    READY = 1
    RUNNING = 2
    ERROR = 3
    EXITED = 4

    CONFIGURING = 5
    STARTING = 6
    STOPPING = 7
    ABORTING = 8
    EXITING = 9


@unique
class RequestEnum(IntEnum):
    """Enumeration of the requests supported by the FSM."""

    PROCESSED = 0
    CONFIGURE = 1
    START = 2
    STOP = 3
    ABORT = 4
    EXIT = 5


###############################################################################
# ADC to V
###############################################################################
@unique
class VoltRange(FloatEnum):
    """ADC volt range depending on the Jumper position.

    Jumper is labeled ``LV`` (1V) and ``HV`` (20V).

    Default is ``LV``.
    """

    LV = 1.0
    HV = 20.0


@unique
class ADCRange(IntEnum):
    """14 bits signed int"""

    MIN = -(1 << 13)
    MAX = (1 << 13) - 1


###############################################################################
# Misc
###############################################################################

EPICS_STRING_SIZE = 60  # w/o `/0` termination
