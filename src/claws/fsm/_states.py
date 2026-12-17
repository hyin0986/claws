"""FSM state implementations for the control system.

This module implements the concrete states of the asynchronous finite-state
machine (FSM), including stable and transitional states.

Stable states represent persistent operating conditions and generally remain
active until a request triggers a transition. Transitional states perform
specific operations, such as configuring the device, starting acquisition,
or closing the output, before returning the next state.

Notes
-----
Each state is responsible for handling exceptions arising from its own
execution. Exceptions must be caught and handled by the corresponding state,
which must return an appropriate resulting state, typically
:class:`StateError`.

The FSM controller does not handle exceptions raised during state execution.
"""

from datetime import datetime
from logging import getLogger
from typing import Self
from zoneinfo import ZoneInfo

from claws.client._device import Device
from claws.data._abort_dump import AbortDump
from claws.data._fsm_cfg import FSMCfg, PVs
from claws.data._versions import Versions
from claws.definitions import StateEnum
from claws.errors import AsyncRogueClientError, OutputError

_LOG = getLogger(__name__)
_TIMEZONE = ZoneInfo("Asia/Tokyo")


###############################################################################
# Stable states
###############################################################################
class StateError:
    """FSM error state.

    Represents an unrecoverable error condition. The FSM remains in this
    state until an ABORT request is issued.

    Parameters
    ----------
    cfg : FSMCfg
        Shared FSM configuration.
    """

    _state_enum = StateEnum.ERROR

    def __init__(self, cfg: FSMCfg) -> None:
        self._cfg = cfg

    def get_enum(self) -> StateEnum:
        return self._state_enum

    def get_cfg(self) -> FSMCfg:
        return self._cfg

    async def run(self) -> Self:
        return self


class StateIdle:
    """FSM idle state.

    Represents the inactive operating condition. No device operations are
    performed while the FSM remains in this state.

    Parameters
    ----------
    cfg : FSMCfg
        Shared FSM configuration.
    """

    _state_enum = StateEnum.IDLE

    def __init__(self, cfg: FSMCfg) -> None:
        self._cfg = cfg

    def get_enum(self) -> StateEnum:
        return self._state_enum

    def get_cfg(self) -> FSMCfg:
        return self._cfg

    async def run(self) -> Self:
        return self


class StateReady:
    _state_enum = StateEnum.READY

    def __init__(self, cfg: FSMCfg) -> None:
        self._cfg = cfg

    def get_enum(self) -> StateEnum:
        return self._state_enum

    def get_cfg(self) -> FSMCfg:
        return self._cfg

    async def run(self) -> Self | StateError:
        if not self.get_cfg().live_tick_sub.is_alive():
            return StateError(self.get_cfg())
        return self


async def _dump_waveform(cfg: FSMCfg, versions: Versions) -> None:
    """Write an abort dump after all waveform subscriptions are updated.

    An abort dump contains the current trigger configuration and the
    corresponding waveforms from all ADC channels. No dump is produced
    until every waveform subscription has received an update.

    Parameters
    ----------
    cfg : FSMCfg
        Shared FSM configuration providing waveform subscriptions, PVs,
        and the output interface.
    version: Versions
        Version identifies of Rogue, FPGA and slow control software

    Raises
    ------
    OutputError
        If writing the abort dump fails.
    """
    if any(not sub.has_update() for sub in cfg.waveform_subs):
        return

    timestamp = datetime.now(tz=_TIMEZONE)

    trg_ctrl = cfg.pvs.trigger_control.to_cfg()
    thr_cfgs = [pv.to_cfg() for pv in cfg.pvs.threshold_triggers]
    tot_cfg = [pv.to_cfg() for pv in cfg.pvs.time_over_threshold_triggers]

    waveforms = [sub.get_waveform() for sub in cfg.waveform_subs]
    assert any(waveform is not None for waveform in waveforms)

    abort = AbortDump(
        versions=versions,
        trigger_ctrl=trg_ctrl,
        threshold_cfgs=thr_cfgs,
        time_over_threshold_cfgs=tot_cfg,
        waveforms=waveforms,  # type: ignore
    )
    await cfg.output.write(abort)

    cfg.pvs.abort_dump_pvs.set(
        timestamp=timestamp,
        waveforms=waveforms,  # type: ignore
    )

    _LOG.info(f"Abort dumped at {timestamp.isoformat()}.")


class StateRunning:
    _state_enum = StateEnum.RUNNING

    def __init__(self, cfg: FSMCfg, versions: Versions) -> None:
        self._cfg = cfg
        self._versions = versions

    def get_enum(self) -> StateEnum:
        return self._state_enum

    def get_cfg(self) -> FSMCfg:
        return self._cfg

    async def run(self) -> Self | StateError:
        try:
            await _dump_waveform(self._cfg, self._versions)
        except OutputError:
            _LOG.exception("Failed to write abort dump!")
            return StateError(cfg=self._cfg)

        if not self._cfg.live_tick_sub.is_alive():
            return StateError(self._cfg)
        return self


class StateExited:
    """FSM exited state.

    Represents successful termination of the FSM. This is a terminal state
    and no further operations are performed. The IOC will terminate after
    few seconds.

    Parameters
    ----------
    cfg : FSMCfg
        Shared FSM configuration.
    """

    _state_enum = StateEnum.EXITED

    def __init__(self, cfg: FSMCfg) -> None:
        self._cfg = cfg

    def get_enum(self) -> StateEnum:
        return self._state_enum

    def get_cfg(self) -> FSMCfg:
        return self._cfg

    async def run(self) -> Self:
        return self


###############################################################################
# Transitional states
###############################################################################


async def _read_pv_update_device(pvs: PVs, device: Device) -> None:
    """Apply the trigger configuration from EPICS PVs to the device.

    Reads the current trigger configuration from the corresponding PV
    objects and applies it to the device, including threshold triggers,
    time-over-threshold triggers, and trigger control.

    Parameters
    ----------
    pvs : PVs
        EPICS PV configuration objects.
    device : Device
        Device interface to which the configuration is applied.

    Raises
    ------
    AsyncRogueClientError
        If communication with the device fails.
    """
    trg_ctrl = pvs.trigger_control.to_cfg()
    trg_thrs = [thr.to_cfg() for thr in pvs.threshold_triggers]
    trg_tots = [tot.to_cfg() for tot in pvs.time_over_threshold_triggers]

    for adc, thr in enumerate(trg_thrs):
        await device.set_threshold_trigger(adc, thr)
    for adc, tot in enumerate(trg_tots):
        await device.set_time_over_threshold_trigger(adc, tot)
    await device.set_trigger_control(trg_ctrl)


class StateConfiguring:
    """FSM configuring state.

    Applies the trigger configuration from EPICS PVs to the device and
    opens the abort dump output.

    Configuration write access is enabled during this state. Existing
    waveform update flags are cleared before applying the configuration.

    Parameters
    ----------
    cfg : FSMCfg
        Shared FSM configuration.

    Notes
    -----
    A successful configuration transitions the FSM to :class:`StateReady`.
    Device communication or output initialization failures transition the
    FSM to :class:`StateError`.
    """

    _state_enum = StateEnum.CONFIGURING

    def __init__(self, cfg: FSMCfg) -> None:
        self._cfg = cfg

    def get_enum(self) -> StateEnum:
        return self._state_enum

    def get_cfg(self) -> FSMCfg:
        return self._cfg

    async def run(self) -> StateReady | StateIdle | StateError:
        self._cfg.enable_cfg_write_access.enable_writes(True)
        for sub in self._cfg.waveform_subs:
            sub.clear_update()
        try:
            await _read_pv_update_device(
                self._cfg.pvs, self._cfg.clients.device
            )
        except AsyncRogueClientError:
            _LOG.exception("Failed to configure device!")
            return StateError(self._cfg)
        try:
            await self._cfg.output.open()
        except OutputError:
            _LOG.exception("Failed to open output!")
            return StateError(self._cfg)
        return StateReady(self._cfg)


class StateStarting:
    """FSM starting state.

    Applies the current trigger configuration to the device before
    transitioning to active acquisition.

    Configuration write access is disabled and
    waveform update flags are cleared before applying the configuration.

    Parameters
    ----------
    cfg : FSMCfg
        Shared FSM configuration.

    Notes
    -----
    Successful device configuration transitions the FSM to
    :class:`StateRunning`. Communication failures transition the FSM to
    :class:`StateError`.
    """

    _state_enum = StateEnum.STARTING

    def __init__(self, cfg: FSMCfg) -> None:
        self._cfg = cfg

    def get_enum(self) -> StateEnum:
        return self._state_enum

    def get_cfg(self) -> FSMCfg:
        return self._cfg

    async def run(self) -> StateRunning | StateReady | StateError:
        """Apply the trigger configuration and start acquisition.

        Returns
        -------
        StateRunning or StateReady or StateError
            The resulting FSM state. On successful configuration,
            :class:`StateRunning` is returned. On failure,
            :class:`StateError` is returned.
        """
        self._cfg.enable_cfg_write_access.enable_writes(False)

        try:
            await _read_pv_update_device(
                self._cfg.pvs, self._cfg.clients.device
            )
        except AsyncRogueClientError:
            _LOG.exception("Failed to configure device!")
            return StateError(self._cfg)

        try:
            versions = await self._cfg.clients.device.get_versions()
        except AsyncRogueClientError:
            _LOG.exception("Failed to read version identifiers.")
            return StateError(self._cfg)

        for sub in self._cfg.waveform_subs:
            sub.clear_update()
        return StateRunning(self._cfg, versions)


class StateStopping:
    _state_enum = StateEnum.STOPPING

    def __init__(self, cfg: FSMCfg) -> None:
        self._cfg = cfg

    def get_enum(self) -> StateEnum:
        return self._state_enum

    def get_cfg(self) -> FSMCfg:
        return self._cfg

    async def run(self) -> StateReady | StateError:
        self._cfg.enable_cfg_write_access.enable_writes(True)
        return StateReady(self._cfg)


class StateAborting:
    """FSM aborting state.

    Performs abort cleanup by enabling configuration write access,
    clearing waveform update flags, and closing the abort dump output.

    Parameters
    ----------
    cfg : FSMCfg
        Shared FSM configuration.

    Notes
    -----
    Successful cleanup transitions the FSM to :class:`StateIdle`.
    """

    _state_enum = StateEnum.ABORTING

    def __init__(self, cfg: FSMCfg) -> None:
        self._cfg = cfg

    def get_enum(self) -> StateEnum:
        return self._state_enum

    def get_cfg(self) -> FSMCfg:
        return self._cfg

    async def run(self) -> StateIdle | StateError:
        self._cfg.enable_cfg_write_access.enable_writes(True)
        for sub in self._cfg.waveform_subs:
            sub.clear_update()
        await self._cfg.output.close()
        return StateIdle(self._cfg)


class StateExiting:
    """FSM exiting state.

    Closes the abort dump output before transitioning to the terminal
    exited state.

    Parameters
    ----------
    cfg : FSMCfg
        Shared FSM configuration.
    """

    _state_enum = StateEnum.EXITING

    def __init__(self, cfg: FSMCfg) -> None:
        self._cfg = cfg

    def get_enum(self) -> StateEnum:
        return self._state_enum

    def get_cfg(self) -> FSMCfg:
        return self._cfg

    async def run(self) -> StateExited:
        await self._cfg.output.close()
        return StateExited(self._cfg)
