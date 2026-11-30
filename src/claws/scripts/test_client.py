import asyncio
from typing import Any, cast
import logging
import pickle
import time
from datetime import timedelta


import numpy as np
import numpy.typing as npt

from claws.data._trigger_cfg import (
    ThresholdTriggerCfg,
    Enabled,
    TriggerDirection,
)
from claws.errors import CLAWSBaseError

from claws.client._device_register import (
    ThresholdTriggerRegisters,
    Register,
)
from claws.client._async_rogue_req_client import (
    AsyncRogueREQClient,
    ZMQClientCfg,
)
from claws.client._async_rogue_sub_client import (
    AsyncRogueSUBClient,
    SubScriptionStatus,
)


PREFIX = "claws.Zynq7SoC.Application.AbortTrigs.ThrTrig[0]"
THRESHOLD_TRIGGER_REGISTERS = ThresholdTriggerRegisters.with_parent_path(
    PREFIX
)

_LOG = logging.getLogger(__name__)


async def _read_helper[T](
    client: AsyncRogueREQClient, register: Register[T]
) -> T:
    return register.unpacker.unpack(await client.get_value(register))


async def read_threshold_trigger(
    client: AsyncRogueREQClient,
) -> ThresholdTriggerCfg:
    _TTR = THRESHOLD_TRIGGER_REGISTERS
    return ThresholdTriggerCfg(
        trigger_threshold=await _read_helper(client, _TTR.trigger_threshold),
        release_threshold=await _read_helper(client, _TTR.release_threshold),
        enable_release_threshold=await _read_helper(
            client, _TTR.enable_release_threshold
        ),
        keep_rearming=await _read_helper(client, _TTR.keep_rearming),
        trigger_direction=await _read_helper(client, _TTR.trigger_direction),
    )


async def _write_helper[T](
    client: AsyncRogueREQClient, register: Register[T], value: T
):
    raw = await client.set_value(register, value)
    response = pickle.loads(raw)
    return response


async def write_threshold_trigger(
    client: AsyncRogueREQClient, threshold: ThresholdTriggerCfg
) -> None:
    _TTR = THRESHOLD_TRIGGER_REGISTERS
    await _write_helper(
        client, _TTR.trigger_threshold, threshold.trigger_threshold
    )
    await _write_helper(
        client, _TTR.release_threshold, threshold.release_threshold
    )
    await _write_helper(
        client,
        _TTR.enable_release_threshold,
        threshold.enable_release_threshold,
    )
    await _write_helper(client, _TTR.keep_rearming, threshold.keep_rearming)
    await _write_helper(
        client, _TTR.trigger_direction, threshold.trigger_direction
    )


class PrintSubscription:
    async def update(self, value: int):
        print("value:", value)

    async def update_status(self, status: SubScriptionStatus):
        print("status:", status)


async def run() -> None:
    subs = {
        THRESHOLD_TRIGGER_REGISTERS.release_threshold: PrintSubscription(),
        THRESHOLD_TRIGGER_REGISTERS.trigger_threshold: PrintSubscription(),
    }

    async with (
        AsyncRogueREQClient(
            cfg=ZMQClientCfg(timeout=timedelta(milliseconds=500))
        ) as client,
        AsyncRogueSUBClient(
            cfg=ZMQClientCfg(timeout=timedelta(milliseconds=500)), subs=subs
        ),
    ):
        begin = time.perf_counter()
        for i in range(1000):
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
            await write_threshold_trigger(client, threshold)
            readback = await read_threshold_trigger(client)
            assert threshold == readback
        end = time.perf_counter()
        print("per request [s]: ", (end - begin) / 1000.0)


def main():
    asyncio.run(run())


if __name__ == "__main__":
    main()
