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
    host: str = ROGUE_DEFAULT_ZMQ_HOST
    port: int = ROGUE_DEFAULT_ZMQ_BASE_PORT


@dataclass(slots=True, frozen=True)
class ZMQClientCfg(ZMQCfg):
    timeout: timedelta = timedelta(seconds=5)
    sub_live_tick_timeout: timedelta = ZMQ_SUB_LIVE_TICK_TIMEOUT
    max_consecutive_failures: int = ZMQ_CLIENT_MAX_CONSECUTIVE_FAILURES
    binary_protocol: bool = True

    def get_port(self) -> int:
        return self.port + 1 if self.binary_protocol else 0


@dataclass(slots=True, frozen=True)
class DeviceCfg:
    host: str = ROGUE_DEFAULT_ZMQ_HOST
    max_buffer_size: int = DEVICE_MAX_BUFFER_SIZE
    sample_rate_hz: int = DEVICE_SAMPLE_RATE_HZ
    mem_map_port: int = ROGUE_MEM_MAP_PORT
    mem_map_offset: int = DEVICE_MEM_MAP_OFFSET
    adc_port_map: dict[int, int] = field(
        default_factory=lambda: get_adc_stream_ports(
            ROGUE_ADC_BASE_PORT, DEVICE_ADCS
        )
    )


@dataclass(slots=True, frozen=True)
class RootCfg:
    name: str = ROGUE_ROOT_NAME
    description: str = ""
    expand: bool = True
    timeout: float = ROGUE_TIMEOUT
    initRead: bool = True
    initWrite: bool = False
    pollEn: bool = False
    maxLog: int = 1000
    unifyLogs: bool = False


@dataclass(slots=True, frozen=True)
class IOCCfg:
    prefix: str = IOC_PREFIX
    print_pv_names: bool = True


@dataclass(slots=True, frozen=True)
class AbortDumpCfg:
    prefix: str = DUMP_PREFIX
    directory: Path = DUMP_DIRECTORY
    file_date_format: str = DUMP_FILE_DATE_FORMAT
    file_timezone: ZoneInfo = DUMP_FILE_TIMEZONE
    file_compressed: bool = DUMP_FILE_COMPRESSED
