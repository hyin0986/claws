import sys
from argparse import ArgumentParser

from claws.data._pyrogue_cfgs import ZMQCfg
from claws.gui import start_gui

from ._parse_args_helper import ZMQArgs, add_zmq_args

_DESCRIPTION = f"{sys.argv[0].split('/')[-1]} connected to ZeroMQ server. It exposes the device tree as well as waveform plots over PyDM GUI."


def parse_args() -> ZMQArgs:
    parser = add_zmq_args(ArgumentParser(description=_DESCRIPTION))
    return parser.parse_args(namespace=ZMQArgs())


def main() -> None:
    args = parse_args()
    cfg = ZMQCfg(host=args.zmq_host, port=args.zmq_base_port)
    start_gui(cfg)


if __name__ == "__main__":
    main()
