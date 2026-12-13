"""PyRogue trigger register definitions.

Defines register configurations for device read/write control, threshold
triggers, and time-over-threshold triggers.
"""

from dataclasses import dataclass, fields, replace
from typing import Final

from claws.data._trigger_cfg import Enabled, TriggerDirection

from ._register import Register
from ._unpacker import (
    Access,
    UnpackInt,
    UnpackIntEnum,
    UnpackProtocol,
    UnpackReadWriteRequest,
)

###############################################################################
# Unpackers
###############################################################################
_UNPACK_UINT32: Final[UnpackProtocol[int]] = UnpackInt(unsigned=True, bits=32)
"""Unsigned 32-bit integer unpacker."""

_UNPACK_TRG_DELAY: Final[UnpackProtocol[int]] = UnpackInt(unsigned=True, bits=32, lower=2)

_UNPACK_UINT16: Final[UnpackProtocol[int]] = UnpackInt(unsigned=True, bits=16)
"""Unsigned 16-bit integer unpacker."""

_UNPACK_ENABLED_ENUM: Final[UnpackProtocol[Enabled]] = UnpackIntEnum(
    enum_type=Enabled
)
"""Enabled enum unpacker."""

_UNPACK_TRIGGER_DIRECTION_ENUM: Final[UnpackProtocol[TriggerDirection]] = (
    UnpackIntEnum(enum_type=TriggerDirection)
)
"""Trigger direction enum unpacker."""

_UNPACK_READ_WRITE_DEVICE: Final[UnpackProtocol[bool]] = (
    UnpackReadWriteRequest()
)
"""Device read/write request unpacker."""

###############################################################################
# Device read/write registers
###############################################################################

READ_DEVICE_REGISTER: Final[Register[bool]] = Register(
    access=Access.WO,
    path="ReadDevice",
    unpacker=_UNPACK_READ_WRITE_DEVICE,
)
"""Register requesting a device read operation."""

WRITE_DEVICE_REGISTER: Final[Register[bool]] = Register(
    access=Access.WO,
    path="WriteDevice",
    unpacker=_UNPACK_READ_WRITE_DEVICE,
)
"""Register requesting a device write operation."""


@dataclass(slots=True, frozen=True)
class ReadWriteDeviceRegister:
    """Register definitions for PyRogue device read/write control.

    Parameters
    ----------
    read_device : Register[bool]
        Device read request register.
    write_device : Register[bool]
        Device write request register.
    """

    read_device: Register[bool] = READ_DEVICE_REGISTER
    write_device: Register[bool] = WRITE_DEVICE_REGISTER

    @staticmethod
    def with_parent_path(parent: str) -> "ReadWriteDeviceRegister":
        """Create register definitions with a parent device path.

        Parameters
        ----------
        parent : str
            Parent path in the PyRogue device tree.

        Returns
        -------
        ReadWriteDeviceRegister
            Register definitions with prefixed paths.
        """
        registers = ReadWriteDeviceRegister()

        return ReadWriteDeviceRegister(
            **{
                field.name: replace(
                    register := getattr(registers, field.name),
                    path=f"{parent}.{register.path}"
                    if parent
                    else register.path,
                )
                for field in fields(registers)
            }
        )


###############################################################################
# Threshold trigger registers
###############################################################################

TRIGGER_THRESHOLD_REGISTER: Final[Register[int]] = Register(
    access=Access.RW,
    path="Threshold",
    unpacker=_UNPACK_UINT16,
)
"""Register defining the trigger threshold."""

HYSTERESIS_REGISTER: Final[Register[int]] = Register(
    access=Access.RW,
    path="Hysteresis",
    unpacker=_UNPACK_UINT16,
)
"""Register defining the trigger hysteresis."""

ENABLE_HYSTERESIS_REGISTER: Final[Register[Enabled]] = Register(
    access=Access.RW,
    path="HysteresisEn",
    unpacker=_UNPACK_ENABLED_ENUM,
)
"""Register enabling or disabling the hysteresis threshold."""

ARM_REGISTER: Final[Register[Enabled]] = Register(
    access=Access.RW,
    path="Arm",
    unpacker=_UNPACK_ENABLED_ENUM,
)
"""Register enabling the trigger manually"""

KEEP_ARMING_REGISTER: Final[Register[Enabled]] = Register(
    access=Access.RW,
    path="KeepArm",
    unpacker=_UNPACK_ENABLED_ENUM,
)
"""Register enabling or disabling automatic trigger re-arming."""

TRIGGER_DIRECTION_REGISTER: Final[Register[TriggerDirection]] = Register(
    access=Access.RW,
    path="Direction",
    unpacker=_UNPACK_TRIGGER_DIRECTION_ENUM,
)
"""Register defining the trigger direction."""


@dataclass(slots=True, frozen=True)
class ThresholdTriggerRegisters(ReadWriteDeviceRegister):
    """Register definitions for a threshold-based trigger.

    Extends device read/write control with threshold, hysteresis, and
    trigger configuration registers.
    """

    trigger_threshold: Register[int] = TRIGGER_THRESHOLD_REGISTER
    """Trigger threshold."""

    hysteresis: Register[int] = HYSTERESIS_REGISTER
    """Trigger hysteresis."""

    enable_hysteresis: Register[Enabled] = ENABLE_HYSTERESIS_REGISTER
    """Enable or disable the hysteresis."""

    arm: Register[Enabled] = ARM_REGISTER
    """manually arming the trigger"""

    keep_rearming: Register[Enabled] = KEEP_ARMING_REGISTER
    """Enable or disable automatic trigger re-arming."""

    trigger_direction: Register[TriggerDirection] = TRIGGER_DIRECTION_REGISTER
    """Trigger direction."""

    @staticmethod
    def with_parent_path(parent: str) -> "ThresholdTriggerRegisters":
        """Create register definitions with a parent device path.

        Parameters
        ----------
        parent : str
            Parent path in the PyRogue device tree.

        Returns
        -------
        ThresholdTriggerRegisters
            Register definitions with prefixed paths.
        """
        registers = ThresholdTriggerRegisters()

        return ThresholdTriggerRegisters(
            **{
                field.name: replace(
                    register := getattr(registers, field.name),
                    path=f"{parent}.{register.path}"
                    if parent
                    else register.path,
                )
                for field in fields(registers)
            }
        )


###############################################################################
# Time-over-threshold trigger registers
###############################################################################

TRIGGER_OVER_THRESHOLD_DURATION: Final[Register[int]] = Register(
    access=Access.RW,
    path="TotCountTrig",
    unpacker=_UNPACK_UINT32,
)
"""Register defining the required time above the trigger threshold."""


@dataclass(slots=True, frozen=True)
class TimeOverThresholdTriggerRegisters(ThresholdTriggerRegisters):
    """Register definitions for a time-over-threshold trigger.

    Extends threshold trigger configuration with a duration threshold.
    """

    duration_threshold: Register[int] = TRIGGER_OVER_THRESHOLD_DURATION
    """Required duration above the trigger threshold."""

    @staticmethod
    def with_parent_path(parent: str) -> "TimeOverThresholdTriggerRegisters":
        """Create register definitions with a parent device path.

        Parameters
        ----------
        parent : str
            Parent path in the PyRogue device tree.

        Returns
        -------
        TimeOverThresholdTriggerRegisters
            Register definitions with prefixed paths.
        """
        registers = TimeOverThresholdTriggerRegisters()

        return TimeOverThresholdTriggerRegisters(
            **{
                field.name: replace(
                    register := getattr(registers, field.name),
                    path=f"{parent}.{register.path}"
                    if parent
                    else register.path,
                )
                for field in fields(registers)
            }
        )


###############################################################################
# Trigger Control Registers
###############################################################################

ENABLE_THRESHOLD_REGISTER: Register[Enabled] = Register(
    access=Access.RW,
    path="ThrEn",
    unpacker=_UNPACK_ENABLED_ENUM,
)

ENABLE_TIME_OVER_THRESHOLD_REGISTER: Register[Enabled] = Register(
    access=Access.RW,
    path="TotEn",
    unpacker=_UNPACK_ENABLED_ENUM,
)

ENABLE_CHANNEL_0_REGISTER: Register[Enabled] = Register(
    access=Access.RW,
    path="Ch0En",
    unpacker=_UNPACK_ENABLED_ENUM,
)

ENABLE_CHANNEL_1_REGISTER: Register[Enabled] = Register(
    access=Access.RW,
    path="Ch1En",
    unpacker=_UNPACK_ENABLED_ENUM,
)

TRIGGER_DELAY_REGISTER: Register[int] = Register(
    access=Access.RW,
    path="TrigDly",
    unpacker=_UNPACK_TRG_DELAY,
)


@dataclass(slots=True, frozen=True)
class TriggerControlRegisters(ReadWriteDeviceRegister):
    enable_threshold: Register[Enabled] = ENABLE_THRESHOLD_REGISTER
    enable_time_over_threshold: Register[Enabled] = (
        ENABLE_TIME_OVER_THRESHOLD_REGISTER
    )
    enable_channel_0: Register[Enabled] = ENABLE_CHANNEL_0_REGISTER
    enable_channel_1: Register[Enabled] = ENABLE_CHANNEL_1_REGISTER

    trigger_delay: Register[int] = TRIGGER_DELAY_REGISTER

    @staticmethod
    def with_parent_path(parent: str) -> "TriggerControlRegisters":
        """Create register definitions with a parent device path.

        Parameters
        ----------
        parent : str
            Parent path in the PyRogue device tree.

        Returns
        -------
        TriggerControlRegisters
            Register definitions with prefixed paths.
        """
        registers = TriggerControlRegisters()

        return TriggerControlRegisters(
            **{
                field.name: replace(
                    register := getattr(registers, field.name),
                    path=f"{parent}.{register.path}"
                    if parent
                    else register.path,
                )
                for field in fields(registers)
            }
        )
