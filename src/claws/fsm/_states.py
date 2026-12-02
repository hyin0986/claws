import asyncio
from datetime import timedelta
from typing import Self


from ._fsm import StateEnum, State


class StateError:
    _state_enum = StateEnum.ERROR

    def __init__(self, timeout=timedelta(milliseconds=100)) -> None:
        self._timeout = timeout

    def get_enum(self) -> StateEnum:
        return self._state_enum

    async def run(self) -> Self:
        await asyncio.sleep(self._timeout.total_seconds())
        return self


class StateIdle:
    _state_enum = StateEnum.IDLE

    def __init__(self, timeout=timedelta(milliseconds=100)) -> None:
        self._timeout = timeout

    def get_enum(self) -> StateEnum:
        return self._state_enum

    async def run(self) -> Self:
        await asyncio.sleep(self._timeout.total_seconds())
        return self


class StateReady:
    _state_enum = StateEnum.READY

    def __init__(self, timeout=timedelta(milliseconds=100)) -> None:
        self._timeout = timeout

    def get_enum(self) -> StateEnum:
        return self._state_enum

    async def run(self) -> Self | StateError:
        await asyncio.sleep(self._timeout.total_seconds())
        return self


class StateRunning:
    _state_enum = StateEnum.RUNNING

    def __init__(self, timeout=timedelta(milliseconds=100)) -> None:
        self._timeout = timeout

    def get_enum(self) -> StateEnum:
        return self._state_enum

    async def run(self) -> Self | StateError:
        await asyncio.sleep(self._timeout.total_seconds())
        return self


class StateConfiguring:
    _state_enum = StateEnum.CONFIGURING

    def __init__(self, timeout=timedelta(milliseconds=100)) -> None:
        self._timeout = timeout

    def get_enum(self) -> StateEnum:
        return self._state_enum

    async def run(self) -> StateReady | StateIdle | StateError:
        await asyncio.sleep(self._timeout.total_seconds())
        return StateReady()


class RequestConfigure:
    async def process(self, state: State) -> StateConfiguring | State:
        if StateEnum.IDLE != state.get_enum():
            return state
        return StateReady()


class RequestStart:
    async def process(self, state: StateReady) -> StateStarting | State:
        if StateEnum.READY != state.get_enum():
            return state
        return StateStarting


class RequestAbort:
    async def process(self, state: State) -> StateAborting:
        return StateAborting()


class RequestExit:
    async def process(self, _state: State) -> StateExiting:
        return StateExiting()
