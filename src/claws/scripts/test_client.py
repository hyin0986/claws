import asyncio
import logging
import time
from datetime import timedelta

from claws.client._async_rogue_req_client import (
    AsyncRogueREQClient,
    ZMQClientCfg,
)
from claws.client._async_rogue_sub_client import (
    AsyncRogueSUBClient,
    SubScriptionStatus,
)
from claws.client._device import Device
from claws.client._device_register import (
    ThresholdTriggerRegisters,
    TimeOverThresholdTriggerRegisters,
)
from claws.data._trigger_cfg import (
    Enabled,
    ThresholdTriggerCfg,
    TimeOverThresholdTriggerCfg,
    TriggerDirection,
)

PREFIX = "claws.Zynq7SoC.Application.AbortTrigs.TotTrig[0]"
THRESHOLD_TRIGGER_REGISTERS = (
    TimeOverThresholdTriggerRegisters.with_parent_path(PREFIX)
)

_LOG = logging.getLogger(__name__)


class PrintSubscription:
    async def update[T](self, value: T):
        print("value:", value)

    async def update_status(self, status: SubScriptionStatus):
        print("status:", status)


async def run() -> None:
    subs = {
        THRESHOLD_TRIGGER_REGISTERS.enable_release_threshold: PrintSubscription(),
    }

    async with (
        Device(
            prefix="claws",
            client=AsyncRogueREQClient(
                cfg=ZMQClientCfg(timeout=timedelta(milliseconds=500))
            ),
        ) as device,
        AsyncRogueSUBClient(
            cfg=ZMQClientCfg(timeout=timedelta(milliseconds=500)), subs=subs
        ),
    ):
        begin = time.perf_counter()
        for i in range(100):
            # threshold = ThresholdTriggerCfg(
            #     trigger_threshold=10 + (i % 0xFF),
            #     release_threshold=(i + 1) % 0xFF,
            #     enable_release_threshold=Enabled.ENABLED
            #     if i & 0x1 == 1
            #     else Enabled.DISABLED,
            #     keep_rearming=Enabled.DISABLED
            #     if i & 0x1 == 1
            #     else Enabled.ENABLED,
            #     trigger_direction=TriggerDirection.BELOW
            #     if i & 0x1 == 1
            #     else TriggerDirection.ABOVE,
            # )
            # await device.set_threshold_trigger(adc=0, cfg=threshold)
            # readback = await device.get_threshold_trigger(adc=0)
            # assert threshold == readback

            time_over_threshold = TimeOverThresholdTriggerCfg(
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
            await device.set_time_over_threshold_trigger(
                adc=0, cfg=time_over_threshold
            )
            # await device.set_time_over_threshold_trigger(
            #                 adc=0, cfg=time_over_threshold
            #             )
            # readback = await device.get_time_over_threshold_trigger(
            #     adc=0
            # )
            # print("adc", (i & 0x1))
            print(time_over_threshold)
            # print(readback)
            # assert time_over_threshold == readback

        end = time.perf_counter()
        print("per request [s]: ", (end - begin) / 1000.0)


def main():
    asyncio.run(run())


if __name__ == "__main__":
    main()
