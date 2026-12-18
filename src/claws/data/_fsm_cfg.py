"""Configuration dataclasses for the FSM and its dependencies."""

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
    """Communication clients used by the FSM."""

    subscription: AsyncRogueSUBClient
    """ZMQ SUB client for receiving device updates."""

    device: Device
    """Device abstraction providing access to the ZMQ REQ client."""


@dataclass(slots=True, frozen=True)
class PVs:
    """EPICS PV groups managed by the FSM."""

    trigger_control: TriggerControlPVs
    """Trigger control PVs."""

    threshold_triggers: list[ThresholdTriggerPVs]
    """Threshold trigger PVs."""

    time_over_threshold_triggers: list[TimeOverThresholdTriggerPVs]
    """Time-over-threshold trigger PVs."""

    abort_dump_pvs: AbortDumpPVs
    """Abort dump PVs."""


@dataclass(slots=True, frozen=True)
class FSMCfg:
    """Dependencies and configuration for the FSM."""

    clients: Clients
    """Communication clients used by the FSM."""

    enable_cfg_write_access: EnableWriteAccess
    """Handle for enabling or disabling configuration write access."""

    pvs: PVs
    """EPICS PV groups managed by the FSM."""

    waveform_subs: list[WaveformSub]
    """Waveform subscriptions containing data captured on beam abort."""

    live_tick_sub: LiveTickSub
    """Live tick subscription used to monitor periodic ZMQ updates."""

    output: Output
    """Output handler for writing abort dump files."""
