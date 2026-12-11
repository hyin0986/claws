from dataclasses import dataclass

from claws.client._async_rogue_sub_client import AsyncRogueSUBClient
from claws.client._device import Device
from claws.client._device_sub_registers import LiveTickSub, WaveformSub
from claws.io import Output
from claws.ioc._abort_dump_pvs import AbortDumpPVs
from claws.ioc._trigger_pvs import (
    ThresholdTriggerPVs,
    TimeOverThresholdTriggerPVs,
    TriggerControlPVs,
)
from claws.tools import EnableWriteAccess


@dataclass(slots=True, frozen=True)
class Clients:
    subscription: AsyncRogueSUBClient
    device: Device


@dataclass(slots=True, frozen=True)
class PVs:
    trigger_control: TriggerControlPVs
    threshold_triggers: list[ThresholdTriggerPVs]
    time_over_threshold_triggers: list[TimeOverThresholdTriggerPVs]
    abort_dump_pvs: AbortDumpPVs


@dataclass(slots=True, frozen=True)
class FSMCfg:
    clients: Clients
    enable_cfg_write_access: EnableWriteAccess
    pvs: PVs
    waveform_subs: list[WaveformSub]
    live_tick_sub: LiveTickSub
    output: Output
