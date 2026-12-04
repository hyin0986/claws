from ._fsm import State, StateEnum
from ._states import (
    StateAborting,
    StateConfiguring,
    StateExiting,
    StateReady,
    StateStarting,
    StateStopping,
)


class RequestConfigure:
    async def process(self, state: State) -> StateConfiguring | State:
        if StateEnum.IDLE != state.get_enum():
            return state
        return StateReady(state.get_cfg())


class RequestStart:
    async def process(self, state: State) -> StateStarting | State:
        if StateEnum.READY != state.get_enum():
            return state
        return StateStarting(state.get_cfg())


class RequestStop:
    async def process(self, state: State) -> StateStopping | State:
        if StateEnum.RUNNING != state.get_enum():
            return state
        return StateStopping(state.get_cfg())


class RequestAbort:
    async def process(self, state: State) -> StateAborting:
        return StateAborting(state.get_cfg())


class RequestExit:
    async def process(self, state: State) -> StateExiting:
        return StateExiting(state.get_cfg())
