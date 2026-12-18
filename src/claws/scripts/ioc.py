import asyncio
import logging
from argparse import ArgumentParser
from dataclasses import replace
from datetime import timedelta
from string import Template

from softioc import alarm, asyncio_dispatcher, builder, softioc

from claws.client._async_rogue_req_client import AsyncRogueREQClient
from claws.client._async_rogue_sub_client import AsyncRogueSUBClient
from claws.client._device import Device
from claws.client._device_sub_registers import (
    LIVE_TICK_REGISTER,
    WAVEFORM_REGISTER,
    LiveTickSub,
    WaveformSub,
)
from claws.client._register import Register
from claws.client._subscription_protocol import SubscriptionProtocol
from claws.data._fsm_cfg import Clients, FSMCfg, PVs
from claws.data._pyrogue_cfgs import (
    AbortDumpCfg,
    IOCCfg,
    RootCfg,
    ZMQClientCfg,
)
from claws.definitions import RequestEnum, StateEnum
from claws.fsm._run_fsm import run_fsm
from claws.io import Output
from claws.ioc import (
    AbortDumpPVs,
    FSMPVs,
    ThresholdTriggerPVs,
    TimeOverThresholdTriggerPVs,
    TriggerControlPVs,
)
from claws.scripts._parse_args_helper import (
    AbortDumpArgs,
    IOCArgs,
    RootArgs,
    ZMQClientArgs,
    add_abort_dump_args,
    add_ioc_args,
    add_root_args,
    add_zmq_client_args,
)
from claws.tools import EnableWriteAccess, setup_logger

setup_logger(log_file=None, log_level=logging.INFO)
_LOG = logging.getLogger("IOC")
_DESCRIPTION = """The IOC connects to the ZeroMQ server and monitors
    device data and status updates. It manages the system configuration
    and control through a finite state machine. Upon a beam abort,
    ADC waveforms from both beams are captured and saved to a dump file."""


class _Args(IOCArgs, ZMQClientArgs, RootArgs, AbortDumpArgs): ...


def parse_args() -> _Args:
    parser = ArgumentParser(description=_DESCRIPTION)
    add_ioc_args(parser)
    add_zmq_client_args(parser)
    add_root_args(parser)
    add_abort_dump_args(parser)
    return parser.parse_args(namespace=_Args())


async def _initialize(
    root_cfg: RootCfg,
    zmq_cfg: ZMQClientCfg,
    ioc_cfg: IOCCfg,
    dump_cfg: AbortDumpCfg,
) -> tuple[FSMPVs[StateEnum, RequestEnum], FSMCfg]:
    enable_cfg_writes = EnableWriteAccess()  # configuration write access
    enable_cfg_writes.enable_writes(True)

    device = Device(
        prefix=root_cfg.name,
        client=AsyncRogueREQClient(zmq_cfg),
        adcs=zmq_cfg.adcs,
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
        abort_dump_pvs=AbortDumpPVs.with_prefix(
            f"{ioc_cfg.prefix}:DUMP",
            adcs=len(trigger_registers.thresholds),
            downsampled_size=512,
        ),
    )

    waveform_subs = [
        WaveformSub()
        for adc in range(len(trigger_registers.time_over_thresholds))
    ]
    WAVEFORM_PATH = Template("${PARENT}.AdcProcessor[${ADC}].WaveformData")
    subs: dict[Register, SubscriptionProtocol] = {  # type: ignore
        replace(
            WAVEFORM_REGISTER,
            path=WAVEFORM_PATH.substitute(PARENT=root_cfg.name, ADC=adc),
        ): waveform_sub
        for adc, waveform_sub in enumerate(waveform_subs)
    }

    LIVE_TICK_PATH = Template("${PARENT}.Time")
    live_tick_sub = LiveTickSub(timeout=zmq_cfg.sub_live_tick_timeout)
    subs.update(
        {
            replace(
                LIVE_TICK_REGISTER,
                path=LIVE_TICK_PATH.substitute(PARENT=root_cfg.name),
            ): live_tick_sub
        }
    )
    subs.update(
        pvs.trigger_control.to_sub(
            enable_cfg_writes, trigger_registers.control
        )
    )
    for pv, trg in zip(pvs.threshold_triggers, trigger_registers.thresholds):
        subs.update(pv.to_sub(enable_cfg_writes, trg))

    for pv, tot in zip(
        pvs.time_over_threshold_triggers,
        trigger_registers.time_over_thresholds,
    ):
        subs.update(pv.to_sub(enable_cfg_writes, tot))

    fsm_pvs = FSMPVs.with_prefix(
        ioc_cfg.prefix,
        state_enum=StateEnum,
        request_enum=RequestEnum,
        state_enum_severity_map={StateEnum.ERROR: alarm.MAJOR_ALARM},
    )

    sub_client = AsyncRogueSUBClient(zmq_cfg, subs=subs)
    fsm_cfg = FSMCfg(
        clients=Clients(subscription=sub_client, device=device),
        pvs=pvs,
        enable_cfg_write_access=enable_cfg_writes,
        live_tick_sub=live_tick_sub,
        waveform_subs=waveform_subs,
        output=Output.with_abort_dump_cfg(dump_cfg),
    )

    return fsm_pvs, fsm_cfg


async def run(
    root_cfg: RootCfg,
    zmq_cfg: ZMQClientCfg,
    ioc_cfg: IOCCfg,
    dump_cfg: AbortDumpCfg,
) -> None:
    loop = asyncio.get_running_loop()
    dispatcher = asyncio_dispatcher.AsyncioDispatcher(loop=loop)

    fsm_pvs, fsm_cfg = await _initialize(root_cfg, zmq_cfg, ioc_cfg, dump_cfg)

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
        sub_live_tick_timeout=args.zmq_sub_live_tick_timeout,
    )
    ioc_cfg = IOCCfg(
        prefix=args.ioc_prefix,
        print_pv_names=True,
    )
    dump_cfg = AbortDumpCfg(
        prefix=args.dump_prefix,
        directory=args.dump_directory,
        file_date_format=args.dump_file_date_format,
        file_timezone=args.dump_file_timezone,
        file_compressed=args.dump_compressed,
    )
    _LOG.info(f"Starting IOC with prefix '{ioc_cfg.prefix}'.")
    _LOG.info(f"Beam aborts are dumped to '{dump_cfg.directory!s}'.")
    asyncio.run(run(roof_cfg, zmq_cfg, ioc_cfg, dump_cfg))


if __name__ == "__main__":
    main()
