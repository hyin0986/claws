import pickle
from dataclasses import dataclass
from types import TracebackType
from typing import Final, Self

from claws.client._device_cfg_registers import (
    ThresholdTriggerRegisters,
    TimeOverThresholdTriggerRegisters,
    TriggerControlRegisters,
)
from claws.client._register import Register
from claws.data._trigger_cfg import (
    ThresholdTriggerCfg,
    TimeOverThresholdTriggerCfg,
    TriggerControlCfg,
)
from claws.errors import AsyncRougeClientError

from ._async_rogue_req_client import AsyncRogueREQClient

_PREFIX_TRIGGER_CTRL: Final[str] = "Zynq7SoC.Application.AbortTrigs"


@dataclass(slots=True, frozen=True)
class TriggerRegisters:
    control: TriggerControlRegisters
    thresholds: list[ThresholdTriggerRegisters]
    time_over_thresholds: list[TimeOverThresholdTriggerRegisters]


def _generate_trigger_registers(prefix: str, adcs: int) -> TriggerRegisters:
    assert adcs > 0, "At least one ADC must be defined."

    TRG_CTRL: Final[str] = f"{prefix}.{_PREFIX_TRIGGER_CTRL}"
    return TriggerRegisters(
        control=TriggerControlRegisters.with_parent_path(TRG_CTRL),
        thresholds=[
            ThresholdTriggerRegisters.with_parent_path(
                f"{TRG_CTRL}.ThrTrig[{adc}]"
            )
            for adc in range(adcs)
        ],
        time_over_thresholds=[
            TimeOverThresholdTriggerRegisters.with_parent_path(
                f"{TRG_CTRL}.TotTrig[{adc}]"
            )
            for adc in range(adcs)
        ],
    )


async def _read_helper[T](client: AsyncRogueREQClient, register: Register[T]):
    return register.unpacker.unpack(await client.get_value(register))


async def _write_helper[T](
    client: AsyncRogueREQClient, register: Register[T], value: T
) -> None:
    raw = await client.set_value(register, value)
    response = pickle.loads(raw)

    if response is None:
        return

    if isinstance(Exception, response):
        raise AsyncRougeClientError(
            "Server execution error on write!"
        ) from response


async def _read_threshold_trigger(
    client: AsyncRogueREQClient,
    registers: ThresholdTriggerRegisters | TimeOverThresholdTriggerRegisters,
) -> ThresholdTriggerCfg:
    return ThresholdTriggerCfg(
        trigger_threshold=await _read_helper(
            client, registers.trigger_threshold
        ),
        release_threshold=await _read_helper(
            client, registers.release_threshold
        ),
        enable_release_threshold=await _read_helper(
            client, registers.enable_release_threshold
        ),
        arm=await _read_helper(client, registers.arm),
        keep_rearming=await _read_helper(client, registers.keep_rearming),
        trigger_direction=await _read_helper(
            client, registers.trigger_direction
        ),
    )


async def _read_time_over_threshold_trigger(
    client: AsyncRogueREQClient, registers: TimeOverThresholdTriggerRegisters
) -> TimeOverThresholdTriggerCfg:
    threshold = await _read_threshold_trigger(client, registers)
    duration_threshold = await _read_helper(
        client, registers.duration_threshold
    )

    return TimeOverThresholdTriggerCfg(
        trigger_threshold=threshold.trigger_threshold,
        release_threshold=threshold.release_threshold,
        enable_release_threshold=threshold.enable_release_threshold,
        keep_rearming=threshold.keep_rearming,
        arm=threshold.arm,
        trigger_direction=threshold.trigger_direction,
        duration_threshold=duration_threshold,
    )


async def _read_trigger_control(
    client: AsyncRogueREQClient, registers: TriggerControlRegisters
) -> TriggerControlCfg:
    return TriggerControlCfg(
        enable_threshold=await _read_helper(
            client, registers.enable_threshold
        ),
        enable_time_over_threshold=await _read_helper(
            client, registers.enable_time_over_threshold
        ),
        enable_channel_0=await _read_helper(
            client, registers.enable_channel_0
        ),
        enable_channel_1=await _read_helper(
            client, registers.enable_channel_1
        ),
    )


async def _write_threshold_trigger(
    client: AsyncRogueREQClient,
    registers: ThresholdTriggerRegisters | TimeOverThresholdTriggerRegisters,
    threshold: ThresholdTriggerCfg,
) -> None:
    await _write_helper(
        client, registers.trigger_threshold, threshold.trigger_threshold
    )
    await _write_helper(
        client, registers.release_threshold, threshold.release_threshold
    )
    # await _write_helper(
    #     client,
    #     registers.enable_release_threshold,
    #     threshold.enable_release_threshold,
    # )
    # await _write_helper(
    #     client,
    #     registers.arm,
    #     threshold.arm,
    # )
    # await _write_helper(
    #     client, registers.keep_rearming, threshold.keep_rearming
    # )
    # await _write_helper(
    #     client, registers.trigger_direction, threshold.trigger_direction
    # )


async def _write_time_over_threshold_trigger(
    client: AsyncRogueREQClient,
    registers: TimeOverThresholdTriggerRegisters,
    threshold: TimeOverThresholdTriggerCfg,
) -> None:
    await _write_threshold_trigger(client, registers, threshold)
    await _write_helper(
        client, registers.duration_threshold, threshold.duration_threshold
    )


async def _write_trigger_control(
    client: AsyncRogueREQClient,
    registers: TriggerControlRegisters,
    cfg: TriggerControlCfg,
) -> None:
    await _write_helper(
        client, registers.enable_threshold, cfg.enable_threshold
    )
    await _write_helper(
        client,
        registers.enable_time_over_threshold,
        cfg.enable_time_over_threshold,
    )
    await _write_helper(
        client, registers.enable_channel_0, cfg.enable_channel_0
    )
    await _write_helper(
        client, registers.enable_channel_1, cfg.enable_channel_1
    )


def _assert_adc_in_range(adc: int, adcs: int) -> None:
    assert 0 <= adc < adcs, (
        f"ADC number of out range! {adc} not in [0, {adcs - 1}]!"
    )


class Device:
    def __init__(self, prefix: str, client: AsyncRogueREQClient):
        self._client: AsyncRogueREQClient = client
        self._trigger_registers = _generate_trigger_registers(prefix, adcs=2)

    async def __aenter__(self) -> Self:
        await self.connect()
        return self

    async def __aexit__(
        self,
        _exc_type: type[BaseException] | None,
        _exc_val: BaseException | None,
        _exc_tb: TracebackType | None,
    ) -> bool | None:
        await self.close()
        return False

    async def connect(self) -> None:
        await self._client.connect()

    async def close(self) -> None:
        await self._client.close()

    async def get_threshold_trigger(self, adc: int) -> ThresholdTriggerCfg:
        adcs = len(self._trigger_registers.thresholds)
        _assert_adc_in_range(adc, adcs)
        return await _read_threshold_trigger(
            self._client, self._trigger_registers.thresholds[adc]
        )

    async def set_threshold_trigger(
        self, adc: int, cfg: ThresholdTriggerCfg
    ) -> None:
        adcs = len(self._trigger_registers.thresholds)
        _assert_adc_in_range(adc, adcs)
        return await _write_threshold_trigger(
            self._client, self._trigger_registers.thresholds[adc], cfg
        )

    async def get_time_over_threshold_trigger(
        self, adc: int
    ) -> TimeOverThresholdTriggerCfg:
        adcs = len(self._trigger_registers.time_over_thresholds)
        _assert_adc_in_range(adc, adcs)

        return await _read_time_over_threshold_trigger(
            self._client, self._trigger_registers.time_over_thresholds[adc]
        )

    async def set_time_over_threshold_trigger(
        self, adc: int, cfg: TimeOverThresholdTriggerCfg
    ) -> None:
        adcs = len(self._trigger_registers.time_over_thresholds)
        _assert_adc_in_range(adc, adcs)
        return await _write_time_over_threshold_trigger(
            self._client,
            self._trigger_registers.time_over_thresholds[adc],
            cfg,
        )

    async def get_trigger_control(self) -> TriggerControlCfg:
        return await _read_trigger_control(
            self._client,
            self._trigger_registers.control,
        )

    async def set_trigger_control(self, cfg: TriggerControlCfg) -> None:
        return await _write_trigger_control(
            self._client, self._trigger_registers.control, cfg
        )

    @property
    def trigger_registers(self) -> TriggerRegisters:
        return self._trigger_registers
