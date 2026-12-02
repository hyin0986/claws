from typing import Protocol
from enum import IntEnum
from datetime import timedelta
import asyncio

class StateEnum(IntEnum):
    IDLE = 0
    READY = 1
    RUNNING = 2
    ERROR = 3
    EXITED = 4

    CONFIGURING = 5
    STARTING = 6
    STOPPING = 7
    ABORTING = 8

class State[StateCfgType](Protocol):
    async def run(self) -> "State":
        ...

    def get_enum(self) -> StateEnum:
        ...

    def get_cfg(self) -> StateCfgType:
        """static configuration, e.g.: register addresses, default values, etc."""
        ...

class Request[InitStateType: State, FinalStateType: State](Protocol):
    async def process(self, state: InitStateType) -> FinalStateType:
        ...


class FSM:
    __slots__ = ["_state"]

    def __init__(self, state: State) -> None:
        self._state: State = state

    async def run(self) -> StateEnum:
        self._state = await self._state.run()
        return self._state.get_enum()

    async def process(self, request: Request) -> StateEnum:
        self._state = await request.process(self._state)
        return self._state.get_enum()


class StateError:
    _state_enum = StateEnum.ERROR

    def __init__(self, timeout=timedelta(milliseconds=100)) -> None:
        self._timeout = timeout

    def get_enum(self) -> StateEnum:
        return self._state_enum

    async def run(self) -> StateError:
        await asyncio.sleep(self._timeout.total_seconds())
        return self

class StateIdle:
    _state_enum = StateEnum.IDLE

    def __init__(self, timeout=timedelta(milliseconds=100)) -> None:
        self._timeout = timeout

    def get_enum(self) -> StateEnum:
        return self._state_enum

    async def run(self) -> StateIdle:
        await asyncio.sleep(self._timeout.total_seconds())
        return self


class StateReady:
    _state_enum = StateEnum.READY

    def __init__(self, timeout=timedelta(milliseconds=100)) -> None:
        self._timeout = timeout

    def get_enum(self) -> StateEnum:
        return self._state_enum

    async def run(self) -> StateReady | StateError:
        await asyncio.sleep(self._timeout.total_seconds())
        return self


class StateRunning:
    _state_enum = StateEnum.READY

    def __init__(self, timeout=timedelta(milliseconds=100)) -> None:
        self._timeout = timeout

    def get_enum(self) -> StateEnum:
        return self._state_enum

    async def run(self) -> StateRunning | StateError:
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
        return self


class RequestConfigure:
    async def process(self, state: State) -> StateReady | State:
        if StateEnum.IDLE != state.get_enum():
            return state
        return StateReady()


class RequestStart:
    async def process(self, state: StateReady) -> StateReady | State:
        if StateEnum.READY != state.get_enum():
            return state
        return StateRunning()

class RequestAbort:
    async def process(self, state: State) -> StateIdle:
        return StateIdle()


class RequestExit:
    async def process(self, _state: State) -> State:
        return StateExiting()
