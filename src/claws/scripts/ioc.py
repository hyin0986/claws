import asyncio
from argparse import ArgumentParser
from datetime import timedelta

from softioc import asyncio_dispatcher, builder, softioc

from claws.client import AsyncRogueREQClient, AsyncRogueSUBClient, Device
from claws.data._pyrogue_cfgs import IOCCfg, RootCfg, ZMQClientCfg
from claws.fsm import Clients, FSMCfg, PVs
from claws.fsm._run_fsm import run_fsm
from claws.ioc import (
    EnableWriteAccess,
    FSMPVs,
    ThresholdTriggerPVs,
    TimeOverThresholdTriggerPVs,
    TriggerControlPVs,
)

from claws.scripts._parse_args_helper import (
    IOCArgs,
    RootArgs,
    ZMQArgs,
    add_ioc_args,
    add_root_args,
    add_zmq_args,
)


class _Args(IOCArgs, ZMQArgs, RootArgs): ...


def parse_args() -> _Args:
    parser = ArgumentParser()
    add_ioc_args(parser)
    add_zmq_args(parser)
    add_root_args(parser)
    return parser.parse_args(namespace=_Args())


async def _initialize(
    root_cfg: RootCfg, zmq_cfg: ZMQClientCfg, ioc_cfg: IOCCfg
) -> tuple[FSMPVs, FSMCfg]:
    enable_cfg_writes = EnableWriteAccess()  # configuration write access
    enable_cfg_writes.enable_writes(True)

    device = Device(
        prefix=root_cfg.name,
        client=AsyncRogueREQClient(zmq_cfg),
    )
    # configuration
    trigger_registers = device.trigger_registers

    pvs = PVs(
        trigger_control=TriggerControlPVs.with_prefix(
            f"{ioc_cfg.prefix}:TRG", enable_cfg_writes
        ),
        threshold_triggers=[
            ThresholdTriggerPVs.with_prefix(
                f"{ioc_cfg.prefix}:TRG:ADC{adc}:THR", enable_cfg_writes
            )
            for adc in range(len(trigger_registers.thresholds))
        ],
        time_over_threshold_triggers=[
            TimeOverThresholdTriggerPVs.with_prefix(
                f"{ioc_cfg.prefix}:TRG:ADC{adc}:TOT", enable_cfg_writes
            )
            for adc in range(len(trigger_registers.time_over_thresholds))
        ],
    )

    subs = pvs.trigger_control.to_sub(
        enable_cfg_writes, trigger_registers.control
    )
    for pv, trg in zip(pvs.threshold_triggers, trigger_registers.thresholds):
        subs.update(pv.to_sub(enable_cfg_writes, trg))

    for pv, tot in zip(
        pvs.time_over_threshold_triggers,
        trigger_registers.time_over_thresholds,
    ):
        subs.update(pv.to_sub(enable_cfg_writes, tot))
    fsm_pvs = FSMPVs.with_prefix(ioc_cfg.prefix)

    sub_client = AsyncRogueSUBClient(zmq_cfg, subs=subs)
    fsm_cfg = FSMCfg(
        clients=Clients(subscription=sub_client, device=device),
        pvs=pvs,
        enable_cfg_write_access=enable_cfg_writes,
    )

    return fsm_pvs, fsm_cfg


async def run(
    root_cfg: RootCfg, zmq_cfg: ZMQClientCfg, ioc_cfg: IOCCfg
) -> None:
    loop = asyncio.get_running_loop()
    dispatcher = asyncio_dispatcher.AsyncioDispatcher(loop=loop)

    fsm_pvs, fsm_cfg = await _initialize(root_cfg, zmq_cfg, ioc_cfg)

    builder.LoadDatabase()
    softioc.iocInit(dispatcher)
    if ioc_cfg.print_pv_names:
        softioc.dbl()

    async with fsm_cfg.clients.device, fsm_cfg.clients.subscription:
        await run_fsm(fsm_cfg, fsm_pvs)


def main() -> None:
    args = parse_args()
    roof_cfg = RootCfg(name=args.root_name, timeout=args.root_timeout)
    zmq_cfg = ZMQClientCfg(
        host=args.zmq_host,
        port=args.zmq_base_port,
        timeout=timedelta(seconds=1),
    )
    ioc_cfg = IOCCfg(
        prefix=args.ioc_prefix,
        dump_directory=args.ioc_dump_directory,
        print_pv_names=args.ioc_print_pv_names,
    )
    asyncio.run(run(roof_cfg, zmq_cfg, ioc_cfg))


if __name__ == "__main__":
    main()
