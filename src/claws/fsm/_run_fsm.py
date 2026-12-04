import asyncio
from datetime import timedelta
from typing import Final

from claws.fsm._fsm_cfg import FSMCfg
from claws.ioc._fsm_pvs import FSMPVs

from ._fsm import FSM, Request, RequestEnum, StateEnum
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


async def _initialize_pvs(cfg: FSMCfg) -> None:
    trg_ctrl = await cfg.clients.device.get_trigger_control()
    cfg.pvs.trigger_control.set(trg_ctrl, process=False)

    for adc, thr_pvs in enumerate(cfg.pvs.threshold_triggers):
        thr = await cfg.clients.device.get_threshold_trigger(adc)
        thr_pvs.set(thr, process=False)

    for adc, tot_pvs in enumerate(cfg.pvs.time_over_threshold_triggers):
        tot = await cfg.clients.device.get_time_over_threshold_trigger(adc)
        tot_pvs.set(tot, process=False)


def _create_request(cur_request: RequestEnum) -> Request | None:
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


async def run_fsm(
    cfg: FSMCfg,
    fsm_pvs: FSMPVs,
    exit_timeout: timedelta = timedelta(seconds=3),
) -> None:
    await _initialize_pvs(cfg)

    fsm = FSM(StateIdle(cfg=cfg))

    cur_request = RequestEnum.PROCESSED
    cur_state = await fsm.run()
    fsm_pvs.set(cur_state, cur_request, process=False)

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

        cur_state = await fsm.run()
        await asyncio.sleep(0.1)

    await asyncio.sleep(exit_timeout.total_seconds())
