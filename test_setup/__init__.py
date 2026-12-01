from random import randint

import pytest

from claws.client._async_rogue_req_client import (
    AsyncRogueREQClient,
    ZMQClientCfg,
)
from claws.client._device import Device

# from claws.client._async_rogue_sub_client import (
#     AsyncRogueSUBClient,
# )
# from claws.client._subscription_protocol import (
#     SubResponse,
#     SubscriptionProtocol,
#     SubStatus,
# )
from claws.data._trigger_cfg import (
    Enabled,
    ThresholdTriggerCfg,
    TriggerDirection,
)
from claws.definitions import ZQM_CLIENT_PREFIX


@pytest.mark.asyncio
async def _test_write_read_sub_threshold_trigger(scans: int = 1000):
    async with Device(
        prefix=ZQM_CLIENT_PREFIX, client=AsyncRogueREQClient(ZMQClientCfg())
    ) as device:
        threshold_registers = device._trigger_registers.thresholds
        max_threshold_value = 0xFF

        max_values = ThresholdTriggerCfg(
            trigger_threshold=max_threshold_value,
            release_threshold=max_threshold_value,
            enable_release_threshold=Enabled.ENABLED,
            arm=Enabled.ENABLED,
            keep_rearming=Enabled.ENABLED,
            trigger_direction=TriggerDirection.ABOVE,
        )

        for adc in range(len(threshold_registers)):
            await device.set_threshold_trigger(adc, max_values)
            readback = device.get_threshold_trigger(adc)
            assert readback == max_values

        min_values = ThresholdTriggerCfg(
            trigger_threshold=0x0,
            release_threshold=0x0,
            enable_release_threshold=Enabled.DISABLED,
            arm=Enabled.DISABLED,
            keep_rearming=Enabled.DISABLED,
            trigger_direction=TriggerDirection.BELOW,
        )

        for adc in range(len(threshold_registers)):
            await device.set_threshold_trigger(adc, min_values)
            readback = device.get_threshold_trigger(adc)
            assert readback == min_values

        for adc in range(scans):
            expected = ThresholdTriggerCfg(
                trigger_threshold=randint(1, max_threshold_value - 1),
                release_threshold=randint(1, max_threshold_value - 1),
                enable_release_threshold=Enabled.DISABLED,
                arm=Enabled.DISABLED,
                keep_rearming=Enabled.DISABLED,
                trigger_direction=TriggerDirection.ABOVE,
            )
            await device.set_threshold_trigger(adc, expected)
            readback = device.get_threshold_trigger(adc)
            assert readback == expected
