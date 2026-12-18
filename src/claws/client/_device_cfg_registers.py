"""PyRogue configuration register definitions.

Defines register layouts and unpackers for device read/write control,
threshold triggers, time-over-threshold triggers, and trigger control.
"""

from dataclasses import dataclass
from typing import Final

from claws.data._trigger_cfg import Enabled, TriggerDirection, SignalEdge

from ._register import Register
from ._register_group import RegisterGroup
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

_UNPACK_TRG_DELAY: Final[UnpackProtocol[int]] = UnpackInt(
    unsigned=True, bits=32, lower=2
)
"""Unsigned 32-bit trigger-delay unpacker with a minimum value of 2."""

_UNPACK_UINT16: Final[UnpackProtocol[int]] = UnpackInt(unsigned=True, bits=16)
"""Unsigned 16-bit integer unpacker."""

_UNPACK_ENABLED_ENUM: Final[UnpackProtocol[Enabled]] = UnpackIntEnum(
    enum_type=Enabled
)
"""Enabled enum unpacker."""

_UNPACK_SIGNAL_EDGE_ENUM: Final[UnpackProtocol[SignalEdge]] = UnpackIntEnum(
    enum_type=SignalEdge
)
"""SignalEdge enum unpacker"""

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
class ReadWriteDeviceRegister(RegisterGroup):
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
"""Register controlling manual trigger arming."""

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

ENABLE_TRIGGER_OUTPUT_REGISTER: Final[Register[Enabled]] = Register(
    access=Access.RW,
    path="TriggerOutEn",
    unpacker=_UNPACK_ENABLED_ENUM,
)
"""Register enabling or disabling the trigger output."""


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
    """Enable or disable manual trigger arming."""

    keep_rearming: Register[Enabled] = KEEP_ARMING_REGISTER
    """Enable or disable automatic trigger re-arming."""

    trigger_direction: Register[TriggerDirection] = TRIGGER_DIRECTION_REGISTER
    """Trigger direction."""

    enable_trigger_output: Register[Enabled] = ENABLE_TRIGGER_OUTPUT_REGISTER
    """Enable or disable the trigger output."""


###############################################################################
# Time-over-threshold trigger registers
###############################################################################

TRIGGER_DURATION_THRESHOLD_REGISTER: Final[Register[int]] = Register(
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

    duration_threshold: Register[int] = TRIGGER_DURATION_THRESHOLD_REGISTER
    """Required duration above the trigger threshold."""


###############################################################################
# Trigger control registers
###############################################################################

TRIGGER_DELAY_REGISTER: Final[Register[int]] = Register(
    access=Access.RW,
    path="TrigDly",
    unpacker=_UNPACK_TRG_DELAY,
)
"""Register defining the trigger delay."""


@dataclass(slots=True, frozen=True)
class TriggerControlRegisters(ReadWriteDeviceRegister):
    """Register definitions for trigger control.

    Extends device read/write control with the trigger-delay register.
    """

    trigger_delay: Register[int] = TRIGGER_DELAY_REGISTER
    """Trigger delay."""


###############################################################################
# Trigger Emulation Registers
# The FW provides a separate set of registers to test new thresholds
# w/o having an impact on the running system
# The prefix will be ``SIM_``
###############################################################################

SIM_ENABLE_REGISTER: Final[Register[Enabled]] = Register(
    access=Access.RW, path="Enable", unpacker=_UNPACK_ENABLED_ENUM
)
"""Enable test threshold counters"""

SIM_ENABLE_EDGE_COUNT_REGISTER: Final[Register[Enabled]] = Register(
    access=Access.RW, path="CountEdges", unpacker=_UNPACK_ENABLED_ENUM
)
"""Enable signal edge counts, the edge direction is set with :const:`~SIM_EDGE_DIRECTION_REGISTER`."""

SIM_EDGE_DIRECTION_REGISTER: Final[Register[SignalEdge]] = Register(
    access=Access.RW, path="EdgeDir", unpacker=_UNPACK_SIGNAL_EDGE_ENUM
)
"""Signal edge direction register"""

SIM_CLEAR_COUNTER_REGISTER: Final[Register[Enabled]] = Register(
    access=Access.WO, path="ClearCounts", unpacker=_UNPACK_ENABLED_ENUM
)
"""Clears Counters on Enabled.ENABLED"""


@dataclass(slots=True, frozen=True)
class SimThresholdCountersCfg(ReadWriteDeviceRegister):
    """Test threshold control registers"""

    enable: Register[Enabled] = SIM_ENABLE_REGISTER
    """enable counting"""
    enable_edge_count: Register[Enabled] = SIM_ENABLE_EDGE_COUNT_REGISTER
    """count edges"""
    trigger_edge: Register[SignalEdge] = SIM_EDGE_DIRECTION_REGISTER
    """signal edge direction"""
    clear_counters: Register[Enabled] = SIM_CLEAR_COUNTER_REGISTER
    """clear counters"""
