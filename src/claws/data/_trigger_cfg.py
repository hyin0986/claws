"""Trigger Configurations"""

from dataclasses import dataclass
from enum import IntEnum, unique


@unique
class Enabled(IntEnum):
    """used to deal with UInt1 definitions"""

    DISABLED = 0
    """typically at to false"""

    ENABLED = 1
    """boolean flag st to true"""


@unique
class SignalEdge(IntEnum):
    """Signal edge"""

    RISING = 0
    """rising edge"""

    FALLING = 1
    """falling edge"""


@unique
class TriggerDirection(IntEnum):
    """Trigger direction"""

    ABOVE = 0
    """triggers above threshold"""

    BELOW = 1
    """Below threshold trigger"""


@dataclass(slots=True, frozen=True)
class ThresholdTriggerCfg:
    """Threshold trigger configuration"""

    trigger_threshold: int = 0
    """Trigger threshold"""

    hysteresis: int = 0
    """Release threshold (hysteresis)"""

    enable_hysteresis: Enabled = Enabled.ENABLED
    """Enable release threshold (hysteresis)"""

    arm: Enabled = Enabled.ENABLED
    """Arm the trigger"""

    keep_rearming: Enabled = Enabled.ENABLED
    """Rearm the trigger"""

    trigger_direction: TriggerDirection = TriggerDirection.ABOVE
    """trigger direction"""

    enable_trigger_output: Enabled = Enabled.ENABLED
    """enable trigger output"""


@dataclass(slots=True, frozen=True)
class TimeOverThresholdTriggerCfg(ThresholdTriggerCfg):
    """Extends the :class:`~ThresholdTrigger` with a duration over threshold."""

    duration_threshold: int = 0
    """Duration over threshold in clock cycles"""


@dataclass(slots=True, frozen=True)
class TriggerControlCfg:
    trigger_delay: int = 2
    """trigger delay in clock cycles"""
