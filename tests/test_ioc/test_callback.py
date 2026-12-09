import asyncio

import pytest
from caproto.asyncio.client import Context

from claws.client._subscription_protocol import SubResponse
from claws.ioc._trigger_pvs import SubInt, ThresholdTriggerPVs
from claws.tools import EnableWriteAccess, EnableWriteWrapper


@pytest.mark.asyncio
async def test_callback() -> None:
    from softioc import asyncio_dispatcher, builder, softioc

    loop = asyncio.get_running_loop()
    dispatcher = asyncio_dispatcher.AsyncioDispatcher(loop=loop)
    # IOC prefix
    builder.SetDeviceName("CLAWS")
    enable_cfg_writes = EnableWriteAccess()

    # w/o main prefix
    # note: name limited to 60 chars + '\0' (cstring)
    pvs = ThresholdTriggerPVs.with_prefix("TEST", access=enable_cfg_writes)
    sub = EnableWriteWrapper(enable_cfg_writes, SubInt(pvs.trigger_threshold))

    builder.LoadDatabase()
    softioc.iocInit(dispatcher)
    # softioc.dbl()

    enable_cfg_writes.enable_writes(True)
    pvs.trigger_threshold.set(0xFFFF, process=False)  # to clear the udf

    # disabled external writes, caput on the terminal shows an error.
    # also callback writes are disabled, need a ref in sub to allow local updates
    # the ref should not cause races since everything runs on the same sync loop.
    enable_cfg_writes.enable_writes(False)

    ctx = Context()

    external_connection = (await ctx.get_pvs("CLAWS:TEST:TRG"))[0]
    for i in range(1000):
        await sub.update(
            SubResponse(
                value=i,
                valueDisp=f"{i}",
                disp="",
                status="NO_ALARM",
                severity="NO_ALARM",
            )
        )
        await external_connection.write([0xFFFF])
        expected = pvs.trigger_threshold.get()
        assert expected == i

    # enable external writes
    enable_cfg_writes.enable_writes(True)
    for i in range(1000):
        await external_connection.write([i])
        assert pvs.trigger_threshold.get() == i


if __name__ == "__main__":
    asyncio.run(test_callback())
