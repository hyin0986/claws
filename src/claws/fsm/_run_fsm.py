"""FSM execution and EPICS PV coordination.

This module implements the main asynchronous FSM execution loop for the
CLAWS control system.

It initializes the EPICS PVs from the current device configuration,
processes incoming FSM requests, executes state transitions, and publishes
the resulting FSM state and request status.

The FSM is initialized in the IDLE state. Requests are read from the
corresponding EPICS PV and dispatched to their request implementations.
Transitional states are executed until they transition to a different
state. The loop terminates when the FSM reaches the EXITED state.

Notes
-----
The FSM state and request PVs are updated without triggering additional
processing during initialization. Subsequent state and request updates
are published through their corresponding PV interfaces.

The exit timeout provides a final delay after reaching EXITED, allowing
pending IOC operations and PV updates to complete.
"""

import asyncio
from datetime import timedelta
from typing import Final

from claws.data._fsm_cfg import FSMCfg
from claws.definitions import RequestEnum, StateEnum
from claws.ioc._fsm_pvs import FSMPVs

from ._fsm import FSM, Request
from ._requests import (
    RequestAbort,
    RequestConfigure,
    RequestExit,
    RequestStart,
    RequestStop,
)
from ._states import StateIdle

_EXPECTED_TRANSITIONAL_STATE: Final[dict[RequestEnum, StateEnum]] = {
    RequestEnum.CONFIGURE: StateEnum.CONFIGURING,
    RequestEnum.START: StateEnum.STARTING,
    RequestEnum.STOP: StateEnum.STOPPING,
    RequestEnum.ABORT: StateEnum.ABORTING,
    RequestEnum.EXIT: StateEnum.EXITING,
}

_FSM_POLL_CYCLE = timedelta(milliseconds=100)
_FSM_EXIT_TIMEOUT = timedelta(seconds=3)


async def _initialize_pvs(cfg: FSMCfg) -> None:
    """Initialize configuration PVs from the current device configuration.

    Reads the current trigger configuration from the device and updates
    the corresponding EPICS PVs without triggering additional processing.

    Parameters
    ----------
    cfg
        Shared FSM configuration providing the device client and PV
        interfaces.

    Raises
    ------
    AsyncRogueClientError
        If communication with the device fails.
    """
    trg_ctrl = await cfg.clients.device.get_trigger_control()
    cfg.pvs.trigger_control.set(trg_ctrl, process=False)

    for adc, thr_pvs in enumerate(cfg.pvs.threshold_triggers):
        thr = await cfg.clients.device.get_threshold_trigger(adc)
        thr_pvs.set(thr, process=False)

    for adc, tot_pvs in enumerate(cfg.pvs.time_over_threshold_triggers):
        tot = await cfg.clients.device.get_time_over_threshold_trigger(adc)
        tot_pvs.set(tot, process=False)


def _create_request(cur_request: RequestEnum) -> Request[FSMCfg] | None:
    """Create the request implementation corresponding to an FSM request.

    Parameters
    ----------
    cur_request
        Request identifier read from the request PV.

    Returns
    -------
    Request[FSMCfg] or None
        Corresponding request implementation, or ``None`` if the request
        is ``PROCESSED``.
    """
    if cur_request == RequestEnum.PROCESSED:
        return None
    elif cur_request == RequestEnum.CONFIGURE:
        return RequestConfigure()
    elif cur_request == RequestEnum.START:
        return RequestStart()
    elif cur_request == RequestEnum.STOP:
        return RequestStop()
    elif cur_request == RequestEnum.ABORT:
        return RequestAbort()
    elif cur_request == RequestEnum.EXIT:
        return RequestExit()

    assert False, f"Failed to handle {cur_request}!"


async def run_fsm(
    cfg: FSMCfg,
    fsm_pvs: FSMPVs[StateEnum, RequestEnum],
    poll_timeout: timedelta = _FSM_POLL_CYCLE,
    exit_timeout: timedelta = _FSM_EXIT_TIMEOUT,
) -> None:
    """Run the asynchronous FSM execution loop.

    Initializes the FSM and its configuration PVs, processes incoming
    requests, and executes state transitions until the FSM reaches EXITED.

    Parameters
    ----------
    cfg
        Shared FSM configuration.
    fsm_pvs
        EPICS PV interfaces for FSM state and request handling.
    poll_timeout
        Timeout before evaluation the next state and/or request.
    exit_timeout
        Delay after reaching EXITED to allow pending operations to complete.
        Defaults to ``_FSM_EXIT_TIMEOUT`` seconds.

    Notes
    -----
    Requests are polled every 100 ms. New requests are processed only after
    the current state transition has completed.
    """
    await _initialize_pvs(cfg)

    fsm = FSM(StateIdle(cfg=cfg))

    cur_request = RequestEnum.PROCESSED
    cur_state = await fsm.run()
    fsm_pvs.set(cur_state, cur_request, process=False)
    poll_timeout_s = poll_timeout.total_seconds()

    while cur_state != StateEnum.EXITED:
        cur_request = fsm_pvs.request.get()

        request = _create_request(cur_request)
        if request is not None:
            expected_state = _EXPECTED_TRANSITIONAL_STATE[cur_request]
            cur_state = await fsm.process(request)
            fsm_pvs.state.set(cur_state)

            while expected_state == cur_state:
                cur_state = await fsm.run()

            fsm_pvs.state.set(cur_state)
            fsm_pvs.request.set(RequestEnum.PROCESSED)

        next_state = await fsm.run()
        if next_state != cur_state:
            cur_state = next_state
            fsm_pvs.state.set(cur_state)
        await asyncio.sleep(poll_timeout_s)

    await asyncio.sleep(exit_timeout.total_seconds())
