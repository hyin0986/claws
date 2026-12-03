import asyncio
from argparse import ArgumentParser
from datetime import timedelta

from softioc import softioc, builder, asyncio_dispatcher

from claws.data import FSMCfg, PVs, Clients
from claws.client import Device, AsyncRogueSUBClient, AsyncRogueREQClient
from claws.ioc import (
    EnableWriteAccess,
    ThresholdTriggerPVs,
    TimeOverThresholdTriggerPVs,
    TriggerControlPVs,
)
from claws.data._pyrogue_cfgs import RootCfg, ZMQClientCfg, IOCCfg

from ._parse_args_helper import (
    ZMQArgs,
    IOCArgs,
    RootArgs,
    add_root_args,
    add_ioc_args,
    add_zmq_args,
)


class _Args(IOCArgs, ZMQArgs, RootArgs): ...


def parse_args() -> _Args:
    parser = ArgumentParser()
    add_ioc_args(parser)
    add_zmq_args(parser)
    add_root_args(parser)
    return parser.parse_args(namespace=_Args())


async def run(
    root_cfg: RootCfg, zmq_cfg: ZMQClientCfg, ioc_cfg: IOCCfg
) -> None:
    loop = asyncio.get_running_loop()
    dispatcher = asyncio_dispatcher.AsyncioDispatcher(loop=loop)
    builder.SetDeviceName(ioc_cfg.prefix)

    device = Device(
        prefix=root_cfg.name,
        client=AsyncRogueREQClient(zmq_cfg),
    )
    enable_cfg_writes = EnableWriteAccess()


def main() -> None:
    args = parse_args()
    roof_cfg = RootCfg(name=args.root_name, timeout=args.root_timeout)
    zmq_cfg = ZMQClientCfg(
        host=args.zmq_host,
        port=args.zmq_base_port,
        timeout=timedelta(seconds=1),
    )
    ioc_cfg = IOCCfg(
        prefix=args.root_name,
        dump_directory=args.ioc_dump_directory,
        print_pv_names=args.ioc_print_pv_names,
    )


if __name__ == "__main__":
    main()
