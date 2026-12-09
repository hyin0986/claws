"""FSM request implementations for the control system.

This module implements the requests that trigger transitions between FSM
states.

Each request evaluates the current state and returns the appropriate next
state. Requests that are not valid for the current state are ignored,
leaving the FSM unchanged.

Notes
-----
Request processing does not perform the state-specific operations required
for a transition. These operations are performed by the corresponding
transitional state's ``run`` method.
"""

from claws.data._fsm_cfg import FSMCfg
from claws.definitions import StateEnum

from ._fsm import State
from ._states import (
    StateAborting,
    StateConfiguring,
    StateExiting,
    StateStarting,
    StateStopping,
)


class RequestConfigure:
    """Request transition from IDLE to CONFIGURING.

    The request is accepted only when the FSM is in the ``IDLE`` state.
    Requests received in any other state are ignored.
    """

    async def process(
        self, state: State[FSMCfg]
    ) -> StateConfiguring | State[FSMCfg]:
        if StateEnum.IDLE != state.get_enum():
            return state
        return StateConfiguring(state.get_cfg())


class RequestStart:
    """Request transition from READY to STARTING.

    The request is accepted only when the FSM is in the ``READY`` state.
    Requests received in any other state are ignored.
    """

    async def process(
        self, state: State[FSMCfg]
    ) -> StateStarting | State[FSMCfg]:
        if StateEnum.READY != state.get_enum():
            return state
        return StateStarting(state.get_cfg())


class RequestStop:
    """Request transition from RUNNING to STOPPING.

    The request is accepted only when the FSM is in the ``RUNNING`` state.
    Requests received in any other state are ignored.
    """

    async def process(
        self, state: State[FSMCfg]
    ) -> StateStopping | State[FSMCfg]:
        if StateEnum.RUNNING != state.get_enum():
            return state
        return StateStopping(state.get_cfg())


class RequestAbort:
    """Request transition to ABORTING.

    The request is accepted regardless of the current FSM state.
    """

    async def process(self, state: State[FSMCfg]) -> StateAborting:
        return StateAborting(state.get_cfg())


class RequestExit:
    """Request transition to EXITING.

    The request is accepted regardless of the current FSM state.
    """

    async def process(self, state: State[FSMCfg]) -> StateExiting:
        return StateExiting(state.get_cfg())
