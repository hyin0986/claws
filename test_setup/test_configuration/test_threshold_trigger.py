import asyncio
from dataclasses import dataclass
from enum import IntEnum
from random import randint

import pytest

from claws.client._async_rogue_req_client import (
    AsyncRogueREQClient,
    ZMQClientCfg,
)
from claws.client._async_rogue_sub_client import (
    AsyncRogueSUBClient,
    SubResponse,
    SubStatus,
)
from claws.client._device import Device
from claws.data._trigger_cfg import (
    Enabled,
    ThresholdTriggerCfg,
    TriggerDirection,
)
from claws.definitions import ZQM_CLIENT_PREFIX
from claws.ioc._tools import EnableWriteAccess, EnableWriteWrapper

from claws.ioc._trigger_pvs import ThresholdTriggerPVs


@dataclass(slots=True)
class ThresholdSub:
    value: int = 0
    status: SubStatus = SubStatus.CONNECTED

    async def update(self, value: SubResponse) -> None:
        self.value = value.value

    async def update_status(self, status: SubStatus) -> None:
        self.status = status


@dataclass(slots=True)
class IntEnumSub[T: IntEnum]:
    value: T
    status: SubStatus = SubStatus.CONNECTED

    async def update(self, value: SubResponse[T | int | str]) -> None:
        enum_type = type(self.value)
        if isinstance(value.value, enum_type):
            self.value = value.value
            return
        if isinstance(value.value, int):
            self.value = enum_type(value.value)
            return
        if isinstance(value.value, str):
            self.value = enum_type[value.value]
            return
        assert False, (
            f"Invalid Enum Type! Got: '{value.value}' typed as '{type(value.value).__name__}'!"
        )

    async def update_status(self, status: SubStatus) -> None:
        self.status = status


@pytest.mark.asyncio
async def test_write_read_sub_threshold_trigger(scans: int = 1000):
    SUB_UPDATE_TIMEOUT = 0.001
    cfg = ZMQClientCfg()
    device = Device(prefix=ZQM_CLIENT_PREFIX, client=AsyncRogueREQClient(cfg))
    threshold_registers = device._trigger_registers.thresholds
    adcs = [
        {
            threshold_registers[0].trigger_threshold: ThresholdSub(),
            threshold_registers[0].release_threshold: ThresholdSub(),
            threshold_registers[0].enable_release_threshold: IntEnumSub(
                Enabled.DISABLED
            ),
            threshold_registers[0].arm: IntEnumSub(Enabled.DISABLED),
            threshold_registers[0].keep_rearming: IntEnumSub(Enabled.DISABLED),
            threshold_registers[0].trigger_direction: IntEnumSub(
                TriggerDirection.BELOW
            ),
        },
        {
            threshold_registers[1].trigger_threshold: ThresholdSub(),
            threshold_registers[1].release_threshold: ThresholdSub(),
            threshold_registers[1].enable_release_threshold: IntEnumSub(
                Enabled.DISABLED
            ),
            threshold_registers[1].arm: IntEnumSub(Enabled.DISABLED),
            threshold_registers[1].keep_rearming: IntEnumSub(Enabled.DISABLED),
            threshold_registers[1].trigger_direction: IntEnumSub(
                TriggerDirection.BELOW
            ),
        },
    ]

    sub_client = AsyncRogueSUBClient(cfg, subs={**adcs[0], **adcs[1]})

    async with device, sub_client:
        max_threshold_value = 0xFF

        max_values = ThresholdTriggerCfg(
            trigger_threshold=max_threshold_value,
            release_threshold=max_threshold_value,
            enable_release_threshold=Enabled.DISABLED,
            arm=Enabled.DISABLED,
            keep_rearming=Enabled.DISABLED,
            trigger_direction=TriggerDirection.ABOVE,
        )

        for adc in range(len(threshold_registers)):
            await device.set_threshold_trigger(adc, max_values)
            readback = await device.get_threshold_trigger(adc)
            assert readback == max_values

            await asyncio.sleep(SUB_UPDATE_TIMEOUT)
            assert (
                adcs[adc][threshold_registers[adc].trigger_threshold].value
                == readback.trigger_threshold
            )
            assert (
                adcs[adc][threshold_registers[adc].release_threshold].value
                == readback.release_threshold
            )
            assert (
                adcs[adc][
                    threshold_registers[adc].enable_release_threshold
                ].value
                == readback.enable_release_threshold
            )
            assert (
                adcs[adc][threshold_registers[adc].arm].value == readback.arm
            )
            assert (
                adcs[adc][threshold_registers[adc].keep_rearming].value
                == readback.keep_rearming
            )
            assert (
                adcs[adc][threshold_registers[adc].trigger_direction].value
                == readback.trigger_direction
            )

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
            readback = await device.get_threshold_trigger(adc)
            assert readback == min_values

            await asyncio.sleep(SUB_UPDATE_TIMEOUT)
            assert (
                adcs[adc][threshold_registers[adc].trigger_threshold].value
                == readback.trigger_threshold
            )
            assert (
                adcs[adc][threshold_registers[adc].release_threshold].value
                == readback.release_threshold
            )
            assert (
                adcs[adc][
                    threshold_registers[adc].enable_release_threshold
                ].value
                == readback.enable_release_threshold
            )
            assert (
                adcs[adc][threshold_registers[adc].arm].value == readback.arm
            )
            assert (
                adcs[adc][threshold_registers[adc].keep_rearming].value
                == readback.keep_rearming
            )
            assert (
                adcs[adc][threshold_registers[adc].trigger_direction].value
                == readback.trigger_direction
            )

        for scan in range(scans):
            expected = ThresholdTriggerCfg(
                trigger_threshold=randint(1, max_threshold_value - 1),
                release_threshold=randint(1, max_threshold_value - 1),
                enable_release_threshold=Enabled.DISABLED,
                arm=Enabled.DISABLED,
                keep_rearming=Enabled.DISABLED,
                trigger_direction=TriggerDirection.ABOVE,
            )
            adc = scan & 0x1
            await device.set_threshold_trigger(adc, expected)
            readback = await device.get_threshold_trigger(adc)
            assert readback == expected

            await asyncio.sleep(SUB_UPDATE_TIMEOUT)
            assert (
                adcs[adc][threshold_registers[adc].trigger_threshold].value
                == readback.trigger_threshold
            )
            assert (
                adcs[adc][threshold_registers[adc].release_threshold].value
                == readback.release_threshold
            )
            assert (
                adcs[adc][
                    threshold_registers[adc].enable_release_threshold
                ].value
                == readback.enable_release_threshold
            )
            assert (
                adcs[adc][threshold_registers[adc].arm].value == readback.arm
            )
            assert (
                adcs[adc][threshold_registers[adc].keep_rearming].value
                == readback.keep_rearming
            )
            assert (
                adcs[adc][threshold_registers[adc].trigger_direction].value
                == readback.trigger_direction
            )


@pytest.mark.asyncio
async def test_pv_updates() -> None:
    from softioc import builder, softioc, asyncio_dispatcher

    loop = asyncio.get_running_loop()
    dispatcher = asyncio_dispatcher.AsyncioDispatcher(loop=loop)
    builder.SetDeviceName("CLAWS")
    enable_cfg_writes = EnableWriteAccess()

    cfg = ZMQClientCfg()
    device = Device(prefix=ZQM_CLIENT_PREFIX, client=AsyncRogueREQClient(cfg))
    registers = device.trigger_registers

    threshold_trigger_pvs = [
        ThresholdTriggerPVs.with_prefix(
            f"ADC{adc}:THR"
        ) for adc in range(len(registers.thresholds))
    ]

    subs = [
        pvs.to_sub(enable_cfg_writes, regs)
        for pvs, regs in zip(threshold_trigger_pvs, registers.thresholds)
    ]

    sub_client = AsyncRogueSUBClient(cfg, subs={**subs[0], **subs[1]})

    builder.LoadDatabase()
    softioc.iocInit(dispatcher)
    softioc.dbl()

    max_threshold_value = 0xFF
    async with device, sub_client:
        for scan in range(1000):
            adc = scan & 0x1

            expected = ThresholdTriggerCfg(
                trigger_threshold=randint(1, max_threshold_value - 1),
                release_threshold=randint(1, max_threshold_value - 1),
                enable_release_threshold=Enabled.DISABLED,
                arm=Enabled.DISABLED,
                keep_rearming=Enabled.DISABLED,
                trigger_direction=TriggerDirection.ABOVE,
            )

            await device.set_threshold_trigger(adc, expected)
            assert threshold_trigger_pvs[adc].to_cfg() == expected


if __name__ == "__main__":
    asyncio.run(test_pv_updates())
