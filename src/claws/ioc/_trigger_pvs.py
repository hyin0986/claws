from dataclasses import dataclass, field
from enum import IntEnum
from threading import Event

from softioc import alarm, builder
from softioc.device import ProcessDeviceSupportOut

from claws.client._device_cfg_registers import (
    ThresholdTriggerRegisters,
    TimeOverThresholdTriggerRegisters,
    TriggerControlRegisters,
)
from claws.client._register import Register
from claws.client._subscription_protocol import (
    SubResponse,
    SubscriptionProtocol,
    SubStatus,
)
from claws.data._trigger_cfg import (
    Enabled,
    ThresholdTriggerCfg,
    TimeOverThresholdTriggerCfg,
    TriggerControlCfg,
    TriggerDirection,
)

from ._tools import enum_fields, EnableWriteAccess


@dataclass(slots=True)
class SubIntEnum[T: IntEnum]:
    pv: ProcessDeviceSupportOut
    _com_error: bool = False

    async def update(self, response: SubResponse[int | str | T]) -> None:
        print("response:", response)
        if self._com_error:
            self.pv.set(
                response.value, severity=alarm.NO_ALARM, alarm=alarm.NO_ALARM
            )
            self._com_error = False
        else:
            self.pv.set(response.value)

    async def update_status(self, status: SubStatus) -> None:
        print("status:", status)
        if status == SubStatus.CONNECTED:
            return

        self._com_error = True
        if status == SubStatus.ERROR:
            self.pv.set_alarm(
                severity=alarm.INVALID_ALARM, alarm=alarm.COMM_ALARM
            )
        elif status == SubStatus.DISCONNECTED:
            self.pv.set_alarm(
                severity=alarm.INVALID_ALARM, alarm=alarm.TIMEOUT_ALARM
            )


@dataclass(slots=True)
class SubInt:
    pv: ProcessDeviceSupportOut
    _com_error: bool = False

    async def update(self, response: SubResponse[int]) -> None:
        if self._com_error:
            self.pv.set(
                response.value,
                severity=alarm.NO_ALARM,
                alarm=alarm.NO_ALARM,
            )
        else:
            self.pv.set(response.value)

        self._com_error = False

    async def update_status(self, status: SubStatus) -> None:
        print("fuck", status)
        if status == SubStatus.CONNECTED:
            return

        if status == SubStatus.ERROR:
            self.pv.set_alarm(
                severity=alarm.INVALID_ALARM,
                alarm=alarm.COMM_ALARM,
            )
        elif status == SubStatus.DISCONNECTED:
            self.pv.set_alarm(
                severity=alarm.INVALID_ALARM,
                alarm=alarm.TIMEOUT_ALARM,
            )

        self._com_error = True


@dataclass(slots=True)
class ThresholdTriggerPVs:
    trigger_threshold: ProcessDeviceSupportOut
    release_threshold: ProcessDeviceSupportOut
    enable_release_threshold: ProcessDeviceSupportOut
    arm: ProcessDeviceSupportOut
    keep_arming: ProcessDeviceSupportOut
    trigger_direction: ProcessDeviceSupportOut

    @classmethod
    def with_prefix(
        cls, prefix: str, access: EnableWriteAccess | None = None
    ) -> "ThresholdTriggerPVs":
        return cls(
            trigger_threshold=builder.longOut(
                f"{prefix}:TriggerThreshold",
                EGU="ADC",
                MDEL=0,
                LOPR=0,
                HOPR=0xFFFF,
                validate=access.validate_write if access is not None else None,
            ),
            release_threshold=builder.longOut(
                f"{prefix}:ReleaseThreshold",
                EGU="ADC",
                MDEL=0,
                LOPR=0,
                HOPR=0xFFFF,
                validate=access.validate_write if access is not None else None,
            ),
            enable_release_threshold=builder.mbbOut(
                f"{prefix}:EnableReleaseThreshold",
                **enum_fields(Enabled),
                validate=access.validate_write if access is not None else None,
            ),
            arm=builder.mbbOut(
                f"{prefix}:Arm",
                **enum_fields(Enabled),
                validate=access.validate_write if access is not None else None,
            ),
            keep_arming=builder.mbbOut(
                f"{prefix}:KeepArming",
                **enum_fields(Enabled),
                validate=access.validate_write if access is not None else None,
            ),
            trigger_direction=builder.mbbOut(
                f"{prefix}:trigger_direction",
                **enum_fields(TriggerDirection),
                validate=access.validate_write if access is not None else None,
            ),
        )

    def to_cfg(self) -> ThresholdTriggerCfg:
        return ThresholdTriggerCfg(
            trigger_threshold=self.trigger_threshold.get(),
            release_threshold=self.release_threshold.get(),
            enable_release_threshold=Enabled(
                self.enable_release_threshold.get()
            ),
            arm=Enabled(self.arm.get()),
            keep_rearming=Enabled(self.keep_arming.get()),
            trigger_direction=TriggerDirection(self.trigger_direction.get()),
        )

    def to_sub(
        self,
        registers: ThresholdTriggerRegisters
        | TimeOverThresholdTriggerRegisters,
    ) -> dict[
        Register,
        SubscriptionProtocol[int] | SubscriptionProtocol[IntEnum],
    ]:
        return {
            registers.trigger_threshold: SubInt(self.trigger_threshold),
            registers.release_threshold: SubInt(self.release_threshold),
            registers.enable_release_threshold: SubIntEnum[Enabled](
                self.enable_release_threshold
            ),
            registers.arm: SubIntEnum[Enabled](self.arm),
            registers.keep_rearming: SubIntEnum[Enabled](self.keep_arming),
            registers.trigger_direction: SubIntEnum[TriggerDirection](
                self.trigger_direction
            ),
        }


@dataclass(slots=True)
class TimeOverThresholdTriggerPVs(ThresholdTriggerPVs):
    duration_threshold: ProcessDeviceSupportOut

    @classmethod
    def with_prefix(
        cls, prefix: str, access: EnableWriteAccess | None = None
    ) -> "TimeOverThresholdTriggerPVs":
        return cls(
            trigger_threshold=builder.longOut(
                f"{prefix}:TriggerThreshold",
                EGU="ADC",
                MDEL=0,
                LOPR=0,
                HOPR=0xFFFF,
                validate=access.validate_write if access is not None else None,
            ),
            release_threshold=builder.longOut(
                f"{prefix}:ReleaseThreshold",
                EGU="ADC",
                MDEL=0,
                LOPR=0,
                HOPR=0xFFFF,
                validate=access.validate_write if access is not None else None,
            ),
            enable_release_threshold=builder.mbbOut(
                f"{prefix}:EnableReleaseThreshold",
                initial_value=Enabled.ENABLED,
                **enum_fields(Enabled),
                validate=access.validate_write if access is not None else None,
            ),
            arm=builder.mbbOut(
                f"{prefix}:Arm",
                initial_value=Enabled.ENABLED,
                **enum_fields(Enabled),
                validate=access.validate_write if access is not None else None,
            ),
            keep_arming=builder.mbbOut(
                f"{prefix}:KeepArming",
                initial_value=Enabled.ENABLED,
                **enum_fields(Enabled),
                validate=access.validate_write if access is not None else None,
            ),
            trigger_direction=builder.mbbOut(
                f"{prefix}:TriggerDirection",
                initial_value=TriggerDirection.ABOVE,
                **enum_fields(TriggerDirection),
                validate=access.validate_write if access is not None else None,
            ),
            duration_threshold=builder.longOut(
                f"{prefix}:DurationThreshold",
                EGU="clock cycles",
                MDEL=0,
                LOPR=0,
                HOPR=0xFFFFFFFF,
                validate=access.validate_write if access is not None else None,
            ),
        )

    def to_cfg(self) -> TimeOverThresholdTriggerCfg:
        return TimeOverThresholdTriggerCfg(
            trigger_threshold=self.trigger_threshold.get(),
            release_threshold=self.release_threshold.get(),
            enable_release_threshold=Enabled(
                self.enable_release_threshold.get()
            ),
            arm=Enabled(self.arm.get()),
            keep_rearming=Enabled(self.keep_arming.get()),
            trigger_direction=TriggerDirection(self.trigger_direction.get()),
            duration_threshold=self.duration_threshold.get(),
        )

    def to_sub(
        self,
        registers: ThresholdTriggerRegisters
        | TimeOverThresholdTriggerRegisters,
    ) -> dict[
        Register,
        SubscriptionProtocol[int] | SubscriptionProtocol[IntEnum],
    ]:
        assert isinstance(registers, TimeOverThresholdTriggerRegisters)
        return {
            **super().to_sub(registers),
            registers.duration_threshold: SubInt(self.duration_threshold),
        }


@dataclass(slots=True)
class TriggerControlPVs:
    enable_threshold: ProcessDeviceSupportOut
    enable_time_over_threshold: ProcessDeviceSupportOut
    enable_channel_0: ProcessDeviceSupportOut
    enable_channel_1: ProcessDeviceSupportOut

    @classmethod
    def with_prefix(
        cls, prefix: str, access: EnableWriteAccess | None = None
    ) -> "TriggerControlPVs":
        return cls(
            enable_threshold=builder.mbbOut(
                f"{prefix}:EnableThreshold",
                initial_value=Enabled.ENABLED,
                **enum_fields(Enabled),
                validate=access.validate_write if access is not None else None,
            ),
            enable_time_over_threshold=builder.mbbOut(
                f"{prefix}:EnableTimeOverThreshold",
                initial_value=Enabled.ENABLED,
                **enum_fields(Enabled),
                validate=access.validate_write if access is not None else None,
            ),
            enable_channel_0=builder.mbbOut(
                f"{prefix}:EnableChannel0",
                initial_value=Enabled.ENABLED,
                **enum_fields(Enabled),
                validate=access.validate_write if access is not None else None,
            ),
            enable_channel_1=builder.mbbOut(
                f"{prefix}:EnableChannel1",
                initial_value=Enabled.ENABLED,
                **enum_fields(Enabled),
                validate=access.validate_write if access is not None else None,
            ),
        )

    def to_cfg(self) -> TriggerControlCfg:
        return TriggerControlCfg(
            enable_threshold=Enabled(self.enable_threshold.get()),
            enable_time_over_threshold=Enabled(
                self.enable_time_over_threshold.get()
            ),
            enable_channel_0=Enabled(self.enable_channel_0.get()),
            enable_channel_1=Enabled(self.enable_channel_1.get()),
        )

    def to_sub(
        self, registers: TriggerControlRegisters
    ) -> dict[
        Register,
        SubscriptionProtocol[int] | SubscriptionProtocol[IntEnum],
    ]:
        return {
            registers.enable_threshold: SubIntEnum[Enabled](
                self.enable_threshold
            ),
            registers.enable_time_over_threshold: SubIntEnum[Enabled](
                self.enable_time_over_threshold
            ),
            registers.enable_channel_0: SubIntEnum[Enabled](
                self.enable_channel_0
            ),
            registers.enable_channel_1: SubIntEnum[Enabled](
                self.enable_channel_1
            ),
        }
