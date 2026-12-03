from dataclasses import dataclass

from claws.client import AsyncRogueSUBClient, Device
from claws.ioc import (
    EnableWriteAccess,
    ThresholdTriggerPVs,
    TimeOverThresholdTriggerPVs,
    TriggerControlPVs,
)


@dataclass(slots=True, frozen=True)
class Clients:
    subscription: AsyncRogueSUBClient
    device: Device


@dataclass(slots=True, frozen=True)
class PVs:
    trigger_control: TriggerControlPVs
    threshold_triggers: list[ThresholdTriggerPVs]
    time_over_threshold_triggers: list[TimeOverThresholdTriggerPVs]


@dataclass(slots=True, frozen=True)
class FSMCfg:
    clients: Clients
    enable_cfg_write_access: EnableWriteAccess
    pvs: PVs
