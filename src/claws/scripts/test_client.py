import asyncio
import logging
import time
from datetime import timedelta

from claws.ioc._tools import EnableWriteAccess
from softioc import asyncio_dispatcher, builder, softioc

from claws.client._async_rogue_req_client import (
    AsyncRogueREQClient,
    ZMQClientCfg,
)
from claws.client._async_rogue_sub_client import (
    AsyncRogueSUBClient,
    SubStatus,
)
from claws.client._device import Device
from claws.data._trigger_cfg import (
    Enabled,
    ThresholdTriggerCfg,
    TriggerDirection,
)
from claws.ioc._trigger_pvs import ThresholdTriggerPVs

_LOG = logging.getLogger(__name__)


class PrintSubscription:
    async def update[T](self, value: T):
        print("value:", value)

    async def update_status(self, status: SubStatus):
        print("status:", status)


async def run() -> None:
    loop = asyncio.get_running_loop()
    dispatcher = asyncio_dispatcher.AsyncioDispatcher(loop=loop)
    builder.SetDeviceName("CLAWS:D7")

    device = Device(
        prefix="claws",
        client=AsyncRogueREQClient(
            cfg=ZMQClientCfg(timeout=timedelta(milliseconds=1000))
        ),
    )
    enable_cfg_writes = EnableWriteAccess()
    adc_0_threshold_pvs = ThresholdTriggerPVs.with_prefix(
        ":CFG:ADC0:TRG:THR", access=enable_cfg_writes
    )
    adc_1_threshold_pvs = ThresholdTriggerPVs.with_prefix(
        ":CFG:ADC1:TRG:THR", access=enable_cfg_writes
    )
    trigger_regs = device.trigger_registers
    subs = {
        **adc_0_threshold_pvs.to_sub(
            enable_cfg_writes, trigger_regs.thresholds[0]
        ),
        **adc_1_threshold_pvs.to_sub(
            enable_cfg_writes, trigger_regs.thresholds[1]
        ),
    }
    sub_client = AsyncRogueSUBClient(
        cfg=ZMQClientCfg(timeout=timedelta(milliseconds=1000)),
        subs=subs,
    )

    builder.LoadDatabase()
    softioc.iocInit(dispatcher)
    softioc.dbl()

    enable_cfg_writes.enable_writes(True)
    async with device, sub_client:
        while True:
            begin = time.perf_counter()
            for i in range(100):
                threshold = ThresholdTriggerCfg(
                    trigger_threshold=10 + (i % 0xFF),
                    release_threshold=(i + 1) % 0xFF,
                    enable_release_threshold=Enabled.ENABLED
                    if i & 0x1 == 1
                    else Enabled.DISABLED,
                    keep_rearming=Enabled.DISABLED
                    if i & 0x1 == 1
                    else Enabled.ENABLED,
                    trigger_direction=TriggerDirection.BELOW
                    if i & 0x1 == 1
                    else TriggerDirection.ABOVE,
                )
                await device.set_threshold_trigger(adc=0, cfg=threshold)
                await asyncio.sleep(3)

            end = time.perf_counter()
            print("update time [s]: ", (end - begin) / 100.0)


def main():
    asyncio.run(run())


if __name__ == "__main__":
    main()
