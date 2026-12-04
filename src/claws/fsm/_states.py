from logging import getLogger
from typing import Self

from claws.client import Device
from claws.errors import AsyncRogueClientError
from claws.fsm import FSMCfg, PVs

from ._fsm import StateEnum

_LOG = getLogger(__name__)


###############################################################################
# Stable states
###############################################################################


class StateError:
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
        return self


class StateRunning:
    _state_enum = StateEnum.RUNNING

    def __init__(self, cfg: FSMCfg) -> None:
        self._cfg = cfg

    def get_enum(self) -> StateEnum:
        return self._state_enum

    def get_cfg(self) -> FSMCfg:
        return self._cfg

    async def run(self) -> Self | StateError:
        return self


class StateExited:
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
    trg_ctrl = pvs.trigger_control.to_cfg()
    trg_thrs = [thr.to_cfg() for thr in pvs.threshold_triggers]
    trg_tots = [tot.to_cfg() for tot in pvs.time_over_threshold_triggers]

    for adc, thr in enumerate(trg_thrs):
        await device.set_threshold_trigger(adc, thr)
    for adc, tot in enumerate(trg_tots):
        await device.set_time_over_threshold_trigger(adc, tot)
    await device.set_trigger_control(trg_ctrl)


class StateConfiguring:
    _state_enum = StateEnum.CONFIGURING

    def __init__(self, cfg: FSMCfg) -> None:
        self._cfg = cfg

    def get_enum(self) -> StateEnum:
        return self._state_enum

    def get_cfg(self) -> FSMCfg:
        return self._cfg

    async def run(self) -> StateReady | StateIdle | StateError:
        self._cfg.enable_cfg_write_access.enable_writes(True)
        try:
            await _read_pv_update_device(
                self._cfg.pvs, self._cfg.clients.device
            )
        except AsyncRogueClientError:
            _LOG.exception("Failed to configure device!")
            return StateError(self._cfg)
        return StateReady(self._cfg)


class StateStarting:
    _state_enum = StateEnum.STARTING

    def __init__(self, cfg: FSMCfg) -> None:
        self._cfg = cfg

    def get_enum(self) -> StateEnum:
        return self._state_enum

    def get_cfg(self) -> FSMCfg:
        return self._cfg

    async def run(self) -> StateRunning | StateReady | StateError:
        self._cfg.enable_cfg_write_access.enable_writes(False)
        try:
            await _read_pv_update_device(
                self._cfg.pvs, self._cfg.clients.device
            )
        except AsyncRogueClientError:
            _LOG.exception("Failed to configure device!")
            return StateError(self._cfg)
        return StateRunning(self._cfg)


class StateStopping:
    _state_enum = StateEnum.ABORTING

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
    _state_enum = StateEnum.ABORTING

    def __init__(self, cfg: FSMCfg) -> None:
        self._cfg = cfg

    def get_enum(self) -> StateEnum:
        return self._state_enum

    def get_cfg(self) -> FSMCfg:
        return self._cfg

    async def run(self) -> StateIdle | StateError:
        self._cfg.enable_cfg_write_access.enable_writes(True)
        return StateIdle(self._cfg)


class StateExiting:
    _state_enum = StateEnum.EXITING

    def __init__(self, cfg: FSMCfg) -> None:
        self._cfg = cfg

    def get_enum(self) -> StateEnum:
        return self._state_enum

    def get_cfg(self) -> FSMCfg:
        return self._cfg

    async def run(self) -> StateExited:
        return StateExited(self._cfg)
