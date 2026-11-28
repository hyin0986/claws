import asyncio
from typing import Any, cast
import logging
import pickle

import numpy as np
import numpy.typing as npt

from claws.data._trigger_cfg import (
    ThresholdTriggerCfg,
    Enabled,
    TriggerDirection,
)
from claws.errors import CLAWSBaseError

from claws.client._redpitaya_registers import (
    ThresholdTriggerRegisters,
    Register,
)
from claws.client._zmq_client import AsyncRougeClient, ZMQClientCfg

PREFIX = "claws.Zynq7SoC.Application.AbortTrigs.ThrTrig[0]"
THRESHOLD_TRIGGER_REGISTERS = ThresholdTriggerRegisters.with_parent_path(
    PREFIX
)

_LOG = logging.getLogger(__name__)


async def _read_helper[T](
    client: AsyncRougeClient, register: Register[T]
) -> T:
    return register.unpacker.unpack(await client.get_value(register))


async def read_threhsold_trigger(
    client: AsyncRougeClient,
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
    client: AsyncRougeClient, register: Register[T], value: T
):
    raw = await client.set_value(register, value)
    response = pickle.loads(raw)
    return response


async def write_threshold_trigger(
    client: AsyncRougeClient, threshold: ThresholdTriggerCfg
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


async def run() -> None:
    async with AsyncRougeClient(cfg=ZMQClientCfg(host="localhost")) as client:
        threshold = ThresholdTriggerCfg(
            trigger_threshold=0xffffffff,
            release_threshold=254,
            enable_release_threshold=Enabled.ENABLED,
            keep_rearming=Enabled.DISABLED,
            trigger_direction=TriggerDirection.BELOW,
        )
        await write_threshold_trigger(client, threshold)
        readback = await read_threhsold_trigger(client)
        assert threshold == readback


def main():
    asyncio.run(run())


if __name__ == "__main__":
    main()
