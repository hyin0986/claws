"""Configuration dataclasses and default settings."""

from dataclasses import dataclass, field
from datetime import timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from claws.definitions import (
    DEVICE_ADCS,
    DEVICE_MAX_BUFFER_SIZE,
    DEVICE_MEM_MAP_OFFSET,
    DEVICE_SAMPLE_RATE_HZ,
    DUMP_DIRECTORY,
    DUMP_FILE_COMPRESSED,
    DUMP_FILE_DATE_FORMAT,
    DUMP_FILE_TIMEZONE,
    DUMP_PREFIX,
    IOC_PREFIX,
    ROGUE_ADC_BASE_PORT,
    ROGUE_DEFAULT_ZMQ_BASE_PORT,
    ROGUE_DEFAULT_ZMQ_HOST,
    ROGUE_MEM_MAP_PORT,
    ROGUE_ROOT_NAME,
    ROGUE_TIMEOUT,
    ZMQ_CLIENT_MAX_CONSECUTIVE_FAILURES,
    ZMQ_SUB_LIVE_TICK_TIMEOUT,
    get_adc_stream_ports,
)


@dataclass(slots=True, frozen=True)
class ZMQCfg:
    """ZMQ server connection settings."""

    host: str = ROGUE_DEFAULT_ZMQ_HOST
    """ZMQ server hostname or IP address, default
    :const:`~claws.definitions.ROGUE_DEFAULT_ZMQ_HOST`."""

    port: int = ROGUE_DEFAULT_ZMQ_BASE_PORT
    """ZMQ server base port, default
    :const:`~claws.definitions.ROGUE_DEFAULT_ZMQ_BASE_PORT`."""


@dataclass(slots=True, frozen=True)
class ZMQClientCfg(ZMQCfg):
    """ZMQ client communication settings."""

    timeout: timedelta = timedelta(seconds=5)
    """REQ client communication timeout, default 5 seconds."""

    sub_live_tick_timeout: timedelta = ZMQ_SUB_LIVE_TICK_TIMEOUT
    """Maximum time between live ticks, default
    :const:`~claws.definitions.ZMQ_SUB_LIVE_TICK_TIMEOUT`."""

    max_consecutive_failures: int = ZMQ_CLIENT_MAX_CONSECUTIVE_FAILURES
    """Maximum consecutive REQ client failures before disconnection, default
    :const:`~claws.definitions.ZMQ_CLIENT_MAX_CONSECUTIVE_FAILURES`."""

    adcs: int = DEVICE_ADCS
    """Number of ADC channels, default :const:`~claws.definitions.DEVICE_ADCS`."""

    binary_protocol: bool = True
    """Use binary (``True``) or JSON (``False``) communication, default ``True``."""

    def get_port(self) -> int:
        """Return the REQ port: ``0`` for JSON or base port + 1 for binary."""
        return self.port + 1 if self.binary_protocol else 0


@dataclass(slots=True, frozen=True)
class DeviceCfg:
    """Red Pitaya device connection and acquisition settings."""

    host: str = ROGUE_DEFAULT_ZMQ_HOST
    """Red Pitaya hostname or IP address, default
    :const:`~claws.definitions.ROGUE_DEFAULT_ZMQ_HOST`."""

    max_buffer_size: int = DEVICE_MAX_BUFFER_SIZE
    """Maximum waveform buffer size in words per ADC channel, default
    :const:`~claws.definitions.DEVICE_MAX_BUFFER_SIZE`."""

    sample_rate_hz: int = DEVICE_SAMPLE_RATE_HZ
    """ADC sampling rate in Hz, default
    :const:`~claws.definitions.DEVICE_SAMPLE_RATE_HZ`."""

    mem_map_port: int = ROGUE_MEM_MAP_PORT
    """TCP port for register memory mapping, default
    :const:`~claws.definitions.ROGUE_MEM_MAP_PORT`."""

    mem_map_offset: int = DEVICE_MEM_MAP_OFFSET
    """Memory-mapped register offset, default
    :const:`~claws.definitions.DEVICE_MEM_MAP_OFFSET`."""

    adc_port_map: dict[int, int] = field(
        default_factory=lambda: get_adc_stream_ports(
            ROGUE_ADC_BASE_PORT, DEVICE_ADCS
        )
    )
    """Mapping of ADC channel indices to TCP stream ports, generated from
    :const:`~claws.definitions.ROGUE_ADC_BASE_PORT` and
    :const:`~claws.definitions.DEVICE_ADCS`."""


@dataclass(slots=True, frozen=True)
class RootCfg:
    """PyRogue device tree root settings.

    Notes
    -----

    The configuration parameters are copied from the ``pyrogue.Root.__init__`` arguments.
    """

    name: str = ROGUE_ROOT_NAME
    """Device tree root name, default
    :const:`~claws.definitions.ROGUE_ROOT_NAME`."""

    description: str = ""
    """Device tree root description, default empty."""

    expand: bool = True
    """Expand the device tree by default, default ``True``."""

    timeout: float = ROGUE_TIMEOUT
    """Device communication timeout in seconds, default
    :const:`~claws.definitions.ROGUE_TIMEOUT`."""

    initRead: bool = True
    """Read device variables during initialization, default ``True``."""

    initWrite: bool = False
    """Write device variables during initialization, default ``False``."""

    pollEn: bool = False
    """Enable automatic variable polling, default ``False``."""

    maxLog: int = 1000
    """Maximum number of retained log messages, default ``1000``."""

    unifyLogs: bool = False
    """Unify log messages across the device tree, default ``False``."""


@dataclass(slots=True, frozen=True)
class IOCCfg:
    """EPICS IOC settings."""

    prefix: str = IOC_PREFIX
    """EPICS PV prefix, default :const:`~claws.definitions.IOC_PREFIX`."""

    print_pv_names: bool = True
    """Print PV names at IOC startup, default ``True``."""


@dataclass(slots=True, frozen=True)
class AbortDumpCfg:
    """Abort waveform dump settings."""

    prefix: str = DUMP_PREFIX
    """Dump filename prefix, default :const:`~claws.definitions.DUMP_PREFIX`."""

    directory: Path = DUMP_DIRECTORY
    """Dump output directory, default :const:`~claws.definitions.DUMP_DIRECTORY`."""

    file_date_format: str = DUMP_FILE_DATE_FORMAT
    """Dump filename date and time format, default
    :const:`~claws.definitions.DUMP_FILE_DATE_FORMAT`."""

    file_timezone: ZoneInfo = DUMP_FILE_TIMEZONE
    """Timezone used for dump timestamps, default
    :const:`~claws.definitions.DUMP_FILE_TIMEZONE`."""

    file_compressed: bool = DUMP_FILE_COMPRESSED
    """Enable dump file compression, default
    :const:`~claws.definitions.DUMP_FILE_COMPRESSED`."""