from dataclasses import asdict, dataclass, fields
from enum import IntEnum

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
from claws.tools import EnableWriteAccess, EnableWriteWrapper, enum_options


@dataclass(slots=True)
class SubIntEnum[T: IntEnum]:
    pv: ProcessDeviceSupportOut
    _com_error: bool = False

    async def update(self, response: SubResponse[int | str | T]) -> None:
        if self._com_error:
            self.pv.set(
                response.value,
                severity=alarm.NO_ALARM,
                alarm=alarm.NO_ALARM,
            )
            self._com_error = False
        else:
            self.pv.set(response.value)

    async def update_status(self, status: SubStatus) -> None:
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
        if not self._com_error:
            self.pv.set(response.value)
        else:
            self.pv.set(
                response.value,
                severity=alarm.NO_ALARM,
                alarm=alarm.NO_ALARM,
                process=False,
            )
            self._com_error = False

    async def update_status(self, status: SubStatus) -> None:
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
    hysteresis: ProcessDeviceSupportOut
    enable_hysteresis: ProcessDeviceSupportOut
    arm: ProcessDeviceSupportOut
    keep_arming: ProcessDeviceSupportOut
    trigger_direction: ProcessDeviceSupportOut
    enable_trigger_output: ProcessDeviceSupportOut

    @staticmethod
    def with_prefix(
        prefix: str, access: EnableWriteAccess | None = None
    ) -> "ThresholdTriggerPVs":
        validate = access.validate_write if access is not None else None
        return ThresholdTriggerPVs(
            trigger_threshold=builder.longOut(
                f"{prefix}:TRG",
                EGU="ADC",
                LOPR=0,
                HOPR=0xFFFF,
                validate=validate,
            ),
            hysteresis=builder.longOut(
                f"{prefix}:HYS",
                EGU="ADC",
                LOPR=0,
                HOPR=0xFFFF,
                validate=validate,
            ),
            enable_hysteresis=builder.mbbOut(
                f"{prefix}:HYS:EN", *enum_options(Enabled), validate=validate
            ),
            arm=builder.mbbOut(
                f"{prefix}:ARM", *enum_options(Enabled), validate=validate
            ),
            keep_arming=builder.mbbOut(
                f"{prefix}:REARM", *enum_options(Enabled), validate=validate
            ),
            trigger_direction=builder.mbbOut(
                f"{prefix}:TRG_DIR",
                *enum_options(TriggerDirection),
                validate=validate,
            ),
            enable_trigger_output=builder.mbbOut(
                f"{prefix}:ENABLE",
                *enum_options(TriggerDirection),
                validate=validate,
            ),
        )

    def set(
        self,
        cfg: ThresholdTriggerCfg | TimeOverThresholdTriggerCfg,
        process: bool = False,
    ) -> None:
        self.trigger_threshold.set(cfg.trigger_threshold, process=process)
        self.hysteresis.set(cfg.hysteresis, process=process)
        self.enable_hysteresis.set(cfg.enable_hysteresis, process=process)
        self.arm.set(cfg.arm, process=process)
        self.keep_arming.set(cfg.keep_rearming, process=process)
        self.trigger_direction.set(cfg.trigger_direction, process=process)
        self.enable_trigger_output.set(
            cfg.enable_trigger_output, process=process
        )

    def to_cfg(self) -> ThresholdTriggerCfg:
        return ThresholdTriggerCfg(
            trigger_threshold=self.trigger_threshold.get(),
            hysteresis=self.hysteresis.get(),
            enable_hysteresis=Enabled(self.enable_hysteresis.get()),
            arm=Enabled(self.arm.get()),
            keep_rearming=Enabled(self.keep_arming.get()),
            trigger_direction=TriggerDirection(self.trigger_direction.get()),
            enable_trigger_output=Enabled(self.enable_trigger_output.get()),
        )

    def to_sub(
        self,
        access: EnableWriteAccess | None,
        registers: ThresholdTriggerRegisters
        | TimeOverThresholdTriggerRegisters,
    ) -> dict[
        Register,  # type: ignore
        SubscriptionProtocol[int] | SubscriptionProtocol[int | IntEnum | str],
    ]:
        return {
            registers.trigger_threshold: EnableWriteWrapper.with_write_access(
                access, SubInt(self.trigger_threshold)
            ),
            registers.hysteresis: EnableWriteWrapper.with_write_access(
                access, SubInt(self.hysteresis)
            ),
            registers.enable_hysteresis: EnableWriteWrapper.with_write_access(
                access, SubIntEnum(self.enable_hysteresis)
            ),
            registers.arm: EnableWriteWrapper.with_write_access(
                access, SubIntEnum(self.arm)
            ),
            registers.keep_rearming: EnableWriteWrapper.with_write_access(
                access, SubIntEnum(self.keep_arming)
            ),
            registers.trigger_direction: EnableWriteWrapper.with_write_access(
                access, SubIntEnum(self.trigger_direction)
            ),
            registers.enable_trigger_output: EnableWriteWrapper.with_write_access(
                access, SubIntEnum[Enabled](self.enable_trigger_output)
            ),
        }


@dataclass(slots=True)
class TimeOverThresholdTriggerPVs(ThresholdTriggerPVs):
    duration_threshold: ProcessDeviceSupportOut

    @staticmethod
    def with_prefix(
        prefix: str, access: EnableWriteAccess | None = None
    ) -> "TimeOverThresholdTriggerPVs":
        validate = access.validate_write if access is not None else None
        base = ThresholdTriggerPVs.with_prefix(prefix, access=access)
        return TimeOverThresholdTriggerPVs(
            **{
                field.name: getattr(base, field.name)
                for field in fields(ThresholdTriggerPVs)
            },
            duration_threshold=builder.longOut(
                f"{prefix}:DUR",
                EGU="clock cycles",
                MDEL=0,
                LOPR=0,
                HOPR=0xFFFF,
                validate=validate,
            ),
        )

    def set(
        self,
        cfg: ThresholdTriggerCfg | TimeOverThresholdTriggerCfg,
        process: bool = False,
    ) -> None:
        assert isinstance(cfg, TimeOverThresholdTriggerCfg)
        super().set(cfg, process=process)
        self.duration_threshold.set(cfg.duration_threshold, process=process)

    def to_cfg(self) -> TimeOverThresholdTriggerCfg:
        return TimeOverThresholdTriggerCfg(
            **asdict(super().to_cfg()),
            duration_threshold=self.duration_threshold.get(),
        )

    def to_sub(
        self,
        access: EnableWriteAccess | None,
        registers: ThresholdTriggerRegisters
        | TimeOverThresholdTriggerRegisters,
    ) -> dict[
        Register,  # type: ignore
        SubscriptionProtocol[int] | SubscriptionProtocol[int | IntEnum | str],
    ]:
        assert isinstance(registers, TimeOverThresholdTriggerRegisters)
        return {
            **super().to_sub(access, registers),
            registers.duration_threshold: EnableWriteWrapper.with_write_access(
                access, SubInt(self.duration_threshold)
            ),
        }


@dataclass(slots=True)
class TriggerControlPVs:
    trigger_delay: ProcessDeviceSupportOut

    @staticmethod
    def with_prefix(
        prefix: str, access: EnableWriteAccess | None = None
    ) -> "TriggerControlPVs":
        validate = access.validate_write if access is not None else None
        return TriggerControlPVs(
            trigger_delay=builder.longOut(
                f"{prefix}:TRG_DLY",
                EGU="clock cycles",
                MDEL=0,
                LOPR=2,
                HOPR=0xFFFF,
                validate=validate,
            ),
        )

    def set(self, cfg: TriggerControlCfg, process: bool = False) -> None:
        self.trigger_delay.set(cfg.trigger_delay, process=process)

    def to_cfg(self) -> TriggerControlCfg:
        return TriggerControlCfg(
            trigger_delay=self.trigger_delay.get(),
        )

    def to_sub(
        self,
        access: EnableWriteAccess | None,
        registers: TriggerControlRegisters,
    ) -> dict[
        Register,  # type: ignore
        SubscriptionProtocol[int | IntEnum | str] | SubscriptionProtocol[int],
    ]:
        return {
            registers.trigger_delay: EnableWriteWrapper.with_write_access(
                access, SubInt(self.trigger_delay)
            ),
        }
