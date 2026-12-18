"""Asynchronous interface for reading and configuring Red Pitaya devices."""

import pickle
from dataclasses import dataclass
from types import TracebackType
from typing import Final, Self

from claws.data._trigger_cfg import (
    ThresholdTriggerCfg,
    TimeOverThresholdTriggerCfg,
    TriggerControlCfg,
)
from claws.data._versions import Versions
from claws.errors import AsyncRogueClientError

from ._async_rogue_req_client import AsyncRogueREQClient
from ._device_cfg_registers import (
    ThresholdTriggerRegisters,
    TimeOverThresholdTriggerRegisters,
    TriggerControlRegisters,
)
from ._version_registers import VersionRegisters
from ._register import Register

_PREFIX_TRIGGER_CTRL: Final[str] = "Zynq7SoC.Application.AbortTrigs"


@dataclass(slots=True, frozen=True)
class TriggerRegisters:
    """Register groups for trigger configuration."""

    control: TriggerControlRegisters
    """Trigger control registers."""

    thresholds: list[ThresholdTriggerRegisters]
    """Threshold trigger registers, indexed by ADC."""

    time_over_thresholds: list[TimeOverThresholdTriggerRegisters]
    """Time-over-threshold trigger registers, indexed by ADC."""


def _generate_trigger_registers(prefix: str, adcs: int) -> TriggerRegisters:
    """Generate trigger register groups for all ADC channels.

    Parameters
    ----------
    prefix : str
        Device tree register path prefix.
    adcs : int
        Number of ADC channels.

    Returns
    -------
    TriggerRegisters
        Generated trigger register mappings.
    """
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


async def _read_helper[T](
    client: AsyncRogueREQClient, register: Register[T]
) -> T:
    """Read and unpack a register value."""
    return register.unpacker.unpack(await client.get_value(register))


async def _write_helper[T](
    client: AsyncRogueREQClient, register: Register[T], value: T
) -> None:
    """Write a register value and handle server-side execution errors.

    Parameters
    ----------
    client : AsyncRogueREQClient
        ZMQ REQ client used for communication.
    register : Register[T]
        Register to write.
    value : T
        Value to write.

    Raises
    ------
    AsyncRogueClientError
        If the server reports an execution error.
    """
    raw = await client.set_value(register, value)
    response = pickle.loads(raw)

    if response is None:
        return

    if isinstance(response, Exception):
        raise AsyncRogueClientError(
            "Server execution error on write!"
        ) from response


async def _read_threshold_trigger(
    client: AsyncRogueREQClient,
    registers: ThresholdTriggerRegisters | TimeOverThresholdTriggerRegisters,
) -> ThresholdTriggerCfg:
    """Read threshold trigger configuration from the device."""
    return ThresholdTriggerCfg(
        trigger_threshold=await _read_helper(
            client, registers.trigger_threshold
        ),
        hysteresis=await _read_helper(client, registers.hysteresis),
        enable_hysteresis=await _read_helper(
            client, registers.enable_hysteresis
        ),
        arm=await _read_helper(client, registers.arm),
        keep_rearming=await _read_helper(client, registers.keep_rearming),
        trigger_direction=await _read_helper(
            client, registers.trigger_direction
        ),
        enable_trigger_output=await _read_helper(
            client, registers.enable_trigger_output
        ),
    )


async def _read_time_over_threshold_trigger(
    client: AsyncRogueREQClient, registers: TimeOverThresholdTriggerRegisters
) -> TimeOverThresholdTriggerCfg:
    """Read time-over-threshold trigger configuration from the device."""
    threshold = await _read_threshold_trigger(client, registers)
    duration_threshold = await _read_helper(
        client, registers.duration_threshold
    )

    return TimeOverThresholdTriggerCfg(
        trigger_threshold=threshold.trigger_threshold,
        hysteresis=threshold.hysteresis,
        enable_hysteresis=threshold.enable_hysteresis,
        keep_rearming=threshold.keep_rearming,
        arm=threshold.arm,
        trigger_direction=threshold.trigger_direction,
        enable_trigger_output=threshold.enable_trigger_output,
        duration_threshold=duration_threshold,
    )


async def _read_trigger_control(
    client: AsyncRogueREQClient, registers: TriggerControlRegisters
) -> TriggerControlCfg:
    """Read trigger control configuration from the device."""
    return TriggerControlCfg(
        trigger_delay=await _read_helper(client, registers.trigger_delay),
    )


async def _write_threshold_trigger(
    client: AsyncRogueREQClient,
    registers: ThresholdTriggerRegisters | TimeOverThresholdTriggerRegisters,
    threshold: ThresholdTriggerCfg,
) -> None:
    """Write threshold trigger configuration to the device."""
    await _write_helper(
        client, registers.trigger_threshold, threshold.trigger_threshold
    )
    await _write_helper(client, registers.hysteresis, threshold.hysteresis)
    await _write_helper(
        client,
        registers.enable_hysteresis,
        threshold.enable_hysteresis,
    )
    await _write_helper(
        client,
        registers.arm,
        threshold.arm,
    )
    await _write_helper(
        client, registers.keep_rearming, threshold.keep_rearming
    )
    await _write_helper(
        client, registers.trigger_direction, threshold.trigger_direction
    )


async def _write_time_over_threshold_trigger(
    client: AsyncRogueREQClient,
    registers: TimeOverThresholdTriggerRegisters,
    threshold: TimeOverThresholdTriggerCfg,
) -> None:
    """Write time-over-threshold trigger configuration to the device."""
    await _write_threshold_trigger(client, registers, threshold)
    await _write_helper(
        client, registers.duration_threshold, threshold.duration_threshold
    )


async def _write_trigger_control(
    client: AsyncRogueREQClient,
    registers: TriggerControlRegisters,
    cfg: TriggerControlCfg,
) -> None:
    """Write trigger control configuration to the device."""
    await _write_helper(client, registers.trigger_delay, cfg.trigger_delay)


def _assert_adc_in_range(adc: int, adcs: int) -> None:
    """Validate an ADC channel index.

    Parameters
    ----------
    adc : int
        ADC channel index.
    adcs : int
        Number of available ADC channels.

    Raises
    ------
    AssertionError
        If ``adc`` is outside the range ``[0, adcs - 1]``.
    """
    assert 0 <= adc < adcs, (
        f"ADC number of out range! {adc} not in [0, {adcs - 1}]!"
    )


def _generate_version_registers(prefix: str) -> VersionRegisters:
    """Generate version register mappings."""
    return VersionRegisters.with_parent_path(prefix)


class Device:
    """Asynchronous interface for configuring and querying a Red Pitaya device.

    Provides access to trigger configurations and firmware/software versions
    through a ZMQ REQ client. Supports asynchronous context management.

    Parameters
    ----------
    prefix : str
        Device tree register path prefix.
    client : AsyncRogueREQClient
        ZMQ REQ client used for device communication.
    adcs : int
        Number of ADC channels available on the device.
    """

    def __init__(self, prefix: str, client: AsyncRogueREQClient, adcs: int):
        self._client: AsyncRogueREQClient = client
        self._trigger_registers = _generate_trigger_registers(prefix, adcs=adcs)
        self._version_registers = _generate_version_registers(prefix)

    async def __aenter__(self) -> Self:
        """Connect to the device and return this instance.

        Returns
        -------
        Self
            Connected device instance.
        """
        await self.connect()
        return self

    async def __aexit__(
        self,
        _exc_type: type[BaseException] | None,
        _exc_val: BaseException | None,
        _exc_tb: TracebackType | None,
    ) -> bool | None:
        """Close the device connection when leaving the context.

        Returns
        -------
        bool
            Always ``False`` so that exceptions are not suppressed.
        """
        await self.close()
        return False

    async def connect(self) -> None:
        """Establish the ZMQ REQ client connection."""
        await self._client.connect()

    async def close(self) -> None:
        """Close the ZMQ REQ client connection."""
        await self._client.close()

    async def get_threshold_trigger(self, adc: int) -> ThresholdTriggerCfg:
        """Read threshold trigger configuration for an ADC channel.

        Parameters
        ----------
        adc : int
            ADC channel index.

        Returns
        -------
        ThresholdTriggerCfg
            Current threshold trigger configuration.
        """
        adcs = len(self._trigger_registers.thresholds)
        _assert_adc_in_range(adc, adcs)
        return await _read_threshold_trigger(
            self._client, self._trigger_registers.thresholds[adc]
        )

    async def set_threshold_trigger(
        self, adc: int, cfg: ThresholdTriggerCfg
    ) -> None:
        """Apply threshold trigger configuration to an ADC channel.

        Parameters
        ----------
        adc : int
            ADC channel index.
        cfg : ThresholdTriggerCfg
            Threshold trigger configuration to apply.

        Raises
        ------
        AsyncRogueClientError
            If the server reports an error while writing the configuration.
        """
        adcs = len(self._trigger_registers.thresholds)
        _assert_adc_in_range(adc, adcs)
        return await _write_threshold_trigger(
            self._client, self._trigger_registers.thresholds[adc], cfg
        )

    async def get_time_over_threshold_trigger(
        self, adc: int
    ) -> TimeOverThresholdTriggerCfg:
        """Read time-over-threshold trigger configuration for an ADC channel.

        Parameters
        ----------
        adc : int
            ADC channel index.

        Returns
        -------
        TimeOverThresholdTriggerCfg
            Current time-over-threshold trigger configuration.
        """
        adcs = len(self._trigger_registers.time_over_thresholds)
        _assert_adc_in_range(adc, adcs)

        return await _read_time_over_threshold_trigger(
            self._client, self._trigger_registers.time_over_thresholds[adc]
        )

    async def set_time_over_threshold_trigger(
        self, adc: int, cfg: TimeOverThresholdTriggerCfg
    ) -> None:
        """Apply time-over-threshold trigger configuration to an ADC channel.

        Parameters
        ----------
        adc : int
            ADC channel index.
        cfg : TimeOverThresholdTriggerCfg
            Time-over-threshold trigger configuration to apply.

        Raises
        ------
        AsyncRogueClientError
            If the server reports an error while writing the configuration.
        """
        adcs = len(self._trigger_registers.time_over_thresholds)
        _assert_adc_in_range(adc, adcs)
        return await _write_time_over_threshold_trigger(
            self._client,
            self._trigger_registers.time_over_thresholds[adc],
            cfg,
        )

    async def get_trigger_control(self) -> TriggerControlCfg:
        """Read global trigger control configuration.

        Returns
        -------
        TriggerControlCfg
            Current trigger control configuration.
        """
        return await _read_trigger_control(
            self._client,
            self._trigger_registers.control,
        )

    async def set_trigger_control(self, cfg: TriggerControlCfg) -> None:
        """Apply global trigger control configuration.

        Parameters
        ----------
        cfg : TriggerControlCfg
            Trigger control configuration to apply.

        Raises
        ------
        AsyncRogueClientError
            If the server reports an error while writing the configuration.
        """
        return await _write_trigger_control(
            self._client, self._trigger_registers.control, cfg
        )

    async def get_versions(self) -> Versions:
        """Read FPGA and Rogue version information from the device.

        Returns
        -------
        Versions
            FPGA firmware and Rogue software version information.
        """
        return Versions(
            fpga_version=await _read_helper(
                self._client, self._version_registers.fpga_version
            ),
            fpga_commit_sha=await _read_helper(
                self._client, self._version_registers.fpga_commit_sha
            ),
            rogue_version=await _read_helper(
                self._client, self._version_registers.rogue_version
            ),
        )

    @property
    def trigger_registers(self) -> TriggerRegisters:
        """Return the trigger register mappings.

        Returns
        -------
        TriggerRegisters
            Register mappings for trigger control, threshold triggers,
            and time-over-threshold triggers.
        """
        return self._trigger_registers