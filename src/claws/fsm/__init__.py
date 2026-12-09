"""Asynchronous finite-state machine for CLAWS.

This package provides the FSM controller, state and request interfaces,
concrete state and request implementations, and the main FSM execution
loop.

The public API is exposed through ``__all__``.
"""

from ._fsm import FSM, Request, State
from ._requests import (
    RequestAbort,
    RequestConfigure,
    RequestExit,
    RequestStart,
)
from ._run_fsm import run_fsm
from ._states import (
    StateAborting,
    StateConfiguring,
    StateError,
    StateExited,
    StateExiting,
    StateIdle,
    StateReady,
    StateRunning,
    StateStarting,
    StateStopping,
)

__all__ = [
    "FSM",
    "Request",
    "RequestAbort",
    "RequestConfigure",
    "RequestExit",
    "RequestStart",
    "State",
    "StateAborting",
    "StateConfiguring",
    "StateError",
    "StateExited",
    "StateExiting",
    "StateIdle",
    "StateReady",
    "StateRunning",
    "StateStarting",
    "StateStopping",
    "run_fsm",
]
