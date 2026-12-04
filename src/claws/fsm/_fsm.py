from enum import IntEnum
from typing import Protocol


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
    EXITING = 9


class RequestEnum(IntEnum):
    PROCESSED = 0
    CONFIGURE = 1
    START = 2
    STOP = 3
    ABORT = 4
    EXIT = 5


class State[StateCfgType](Protocol):
    async def run(self) -> "State": ...

    def get_enum(self) -> StateEnum: ...

    def get_cfg(self) -> StateCfgType:
        """static configuration, e.g.: register addresses, default values, etc."""
        ...


class Request[InitStateType: State, FinalStateType: State](Protocol):
    async def process(self, state: InitStateType) -> FinalStateType: ...


class FSM:
    __slots__ = ["_state"]

    def __init__(self, state: State) -> None:
        self._state: State = state

    def current_state_enum(self) -> StateEnum:
        return self._state.get_enum()

    async def run(self) -> StateEnum:
        self._state = await self._state.run()
        return self._state.get_enum()

    async def process(self, request: Request) -> StateEnum:
        self._state = await request.process(self._state)
        return self._state.get_enum()
