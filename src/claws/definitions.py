from os import getenv
from pathlib import Path

from dotenv import load_dotenv

from claws.resources import DEFAULT_DOTENV_PATH

load_dotenv(DEFAULT_DOTENV_PATH, override=False)

###############################################################################
# Device Settings
###############################################################################
DEVICE_ADCS = int(getenv("DEVICE_ADCS", "2"), 0)
DEVICE_MEM_MAP_OFFSET = int(getenv("DEVICE_MEM_MAP_OFFSET", "0x40000000"), 0)
DEVICE_MAX_BUFFER_SIZE = int(getenv("DEVICE_MAX_BUFFER_SIZE", "0x4000"), 0)
DEVICE_SAMPLE_RATE_HZ = int(getenv("DEVICE_SAMPLE_RATE_HZ", "125000000"), 0)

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
# Discovery Server
###############################################################################
DISCOVERY_PORT_OFFSET = int(getenv("DISCOVERY_PORT_OFFSET", "3"))

###############################################################################
# ZMQ Client REQ and SUB Configuration
###############################################################################
ZMQ_CLIENT_MAX_CONSECUTIVE_FAILURES = int(
    getenv("ZMQ_CLIENT_MAX_CONSECUTIVE_FAILURES", "5")
)

###############################################################################
# IOC
###############################################################################
IOC_PREFIX = getenv("IOC_PREFIX", "CLAWS")
IOC_ABORT_DUMP_DIRECTORY = getenv(
    "IOC_ABORT_DUMP_DIRECTORY", str(Path.home() / "dump")
)
