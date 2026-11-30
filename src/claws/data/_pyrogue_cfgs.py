from dataclasses import dataclass, field
from datetime import timedelta

from claws.definitions import (
    DEVICE_ADCS,
    DEVICE_MAX_BUFFER_SIZE,
    DEVICE_MEM_MAP_OFFSET,
    DEVICE_SAMPLE_RATE_HZ,
    ROGUE_ADC_BASE_PORT,
    ROGUE_DEFAULT_ZMQ_BASE_PORT,
    ROGUE_MEM_MAP_PORT,
    ZMQ_CLIENT_MAX_CONSECUTIVE_FAILURES,
    ZQM_CLIENT_PREFIX,
    get_adc_stream_ports,
)


@dataclass(slots=True, frozen=True)
class ZMQCfg:
    host: str = "localhost"
    port: int = ROGUE_DEFAULT_ZMQ_BASE_PORT


@dataclass(slots=True, frozen=True)
class ZMQClientCfg(ZMQCfg):
    timeout: timedelta = timedelta(milliseconds=100)
    binary_protocol: bool = True
    max_consecutive_failures = ZMQ_CLIENT_MAX_CONSECUTIVE_FAILURES

    def get_port(self) -> int:
        return self.port + 1 if self.binary_protocol else 0


@dataclass(slots=True, frozen=True)
class DeviceCfg:
    host: str = "localhost"
    mem_map_port: int = ROGUE_MEM_MAP_PORT
    mem_map_offset: int = DEVICE_MEM_MAP_OFFSET
    adc_port_map: dict[int, int] = field(
        default_factory=lambda: get_adc_stream_ports(
            ROGUE_ADC_BASE_PORT, DEVICE_ADCS
        )
    )
    max_buffer_size: int = DEVICE_MAX_BUFFER_SIZE
    sample_rate_hz: int = DEVICE_SAMPLE_RATE_HZ


@dataclass(slots=True, frozen=True)
class RootCfg:
    name: str | None = ZQM_CLIENT_PREFIX
    description: str = ""
    expand: bool = True
    timeout: float = 1.0
    initRead: bool = True
    initWrite: bool = False
    pollEn: bool = True
    maxLog: int = 1000
    unifyLogs: bool = False
