import argparse
import logging
import sys
from pathlib import Path

import pyrogue

from claws.data._pyrogue_cfgs import DeviceCfg, RootCfg, ZMQCfg
from claws.definitions import get_adc_stream_ports
from claws.scripts._parse_args_helper import (
    DeviceArgs,
    RootArgs,
    ZMQArgs,
    add_device_args,
    add_root_args,
    add_zmq_args,
)
from claws.server import compose_root, dump_pyrogue_variables
from claws.tools import setup_logger

setup_logger(log_file=None, log_level=logging.INFO)
_LOG = logging.getLogger("ZMQ SERVER")

_DESCRIPTION = f"""{sys.argv[0].split("/")[-1]} connects to the Red Pitaya via 
the TCP socket and provides monitoring and control over a dedicated ZeroMQ 
server."""


class _Arguments(ZMQArgs, DeviceArgs, RootArgs):
    dump_variables: Path


def _is_writeable_file(arg: str) -> Path:
    path = Path(arg)

    try:
        with path.open("wb"):
            ...
    except OSError as err:
        raise argparse.ArgumentTypeError(f"'{arg}' is not writeable!") from err

    return path


def parse_args() -> _Arguments:
    parser = argparse.ArgumentParser(description=_DESCRIPTION)

    parser = add_zmq_args(parser)
    parser = add_device_args(parser)
    parser = add_root_args(parser)

    parser.add_argument(
        "--dump_variables",
        type=_is_writeable_file,
        default=None,
        help="Dump all variables to the specified path, default is `None`.",
    )

    return parser.parse_args(namespace=_Arguments())


def main() -> None:
    args = parse_args()

    zmq_cfg = ZMQCfg(host=args.zmq_host, port=args.zmq_base_port)
    dev_cfg = DeviceCfg(
        host=args.device_host,
        mem_map_port=args.device_mem_port,
        adc_port_map=get_adc_stream_ports(base_port=args.device_adc_base_port),
    )
    root_cfg = RootCfg(name=args.root_name, timeout=args.root_timeout)

    root = compose_root(root_cfg=root_cfg, zmq_cfg=zmq_cfg, device_cfg=dev_cfg)
    args.dump_variables = Path("variables.yml")

    _LOG.info("Starting ZMQ Server.")
    _LOG.info(
        f"Register DMA: {dev_cfg.host}:{dev_cfg.mem_map_port}, "
        f"{zmq_cfg.host}:{zmq_cfg.port + 1}"
    )
    _LOG.info(
        f"ADC Streams: {dev_cfg.host}:"
        f"[{', '.join(str(entry) for entry in dev_cfg.adc_port_map)}]"
    )
    with root.root:
        if args.dump_variables is not None:
            dump_pyrogue_variables(root.root, args.dump_variables)
        pyrogue.waitCntrlC()


if __name__ == "__main__":
    main()
