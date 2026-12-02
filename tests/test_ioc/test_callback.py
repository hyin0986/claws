import asyncio

import pytest

from claws.ioc._trigger_pvs import ThresholdTriggerPVs, SubInt, SubResponse
from claws.ioc._tools import EnableWriteAccess
from claws.client._device_cfg_registers import ThresholdTriggerRegisters

@pytest.mark.asyncio
async def test_callback() -> None:
    from softioc import softioc, asyncio_dispatcher, builder

    loop = asyncio.get_running_loop()
    dispatcher = asyncio_dispatcher.AsyncioDispatcher(loop=loop)
    builder.SetDeviceName("CLAWS")
    enable_cfg_writes = EnableWriteAccess()
    pvs = ThresholdTriggerPVs.with_prefix("TEST", access=enable_cfg_writes)
    sub = SubInt(pvs.trigger_threshold)

    builder.LoadDatabase()
    softioc.iocInit(dispatcher)
    ## softioc.dbl()

    enable_cfg_writes.enable_writes(True)
    pvs.trigger_threshold.set(0xffff, process=False)
    init = pvs.trigger_threshold.get()
    enable_cfg_writes.enable_writes(False)
    while 1:
        for i in range(100):
            await sub.update(SubResponse(value=i, valueDisp=f"{i}", disp="fomat_str", status="Broken",severity="dead"))
            expected = pvs.trigger_threshold.get()
            assert expected == 0xffff
            await asyncio.sleep(1)

    enable_cfg_writes.enable_writes(True)
    for i in range(100):
        await sub.update(SubResponse(value=i, valueDisp=f"{i}", disp="fomat_str", status="Broken",severity="dead"))
        assert pvs.trigger_threshold.get() == i
        await asyncio.sleep(0.1)


if __name__ == "__main__":
    asyncio.run(test_callback())



