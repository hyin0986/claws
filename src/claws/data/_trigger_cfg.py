"""Trigger Configurations"""

from enum import IntEnum, unique
from dataclasses import dataclass


@unique
class Enabled(IntEnum):
    """used to deal with UInt1 defintions"""

    DISABLED = 0
    """typically at to false"""

    ENABLED = 1
    """boolean flag st to true"""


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

    release_threshold: int = 0
    """Release threshold (hysteresis)"""

    enable_release_threshold: Enabled = Enabled.ENABLED
    """Enable release threshold (hysteresis)"""

    keep_rearming: Enabled = Enabled.ENABLED
    """Rearm the trigger"""

    trigger_direction: TriggerDirection = TriggerDirection.ABOVE
    """trigger direction"""


@dataclass(slots=True, frozen=True)
class DurationOverThresholdTriggerCfg(ThresholdTriggerCfg):
    """Extends the :class:`~TresholdTrigger` with a duration over threshold."""

    duration_threshold: int = 0
    """Duration over threshold in clock cycles"""
