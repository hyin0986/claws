"""Data structures for storing beam-abort waveform dumps."""

from dataclasses import dataclass, field

import numpy as np
import numpy.typing as npt

from ._trigger_cfg import (
    ThresholdTriggerCfg,
    TimeOverThresholdTriggerCfg,
    TriggerControlCfg,
)
from ._versions import Versions


@dataclass(slots=True)
class AbortDump:
    """Container for waveform data and configuration captured on beam abort."""

    versions: Versions = field(default_factory=Versions)
    """Software and firmware version information."""

    trigger_ctrl: TriggerControlCfg = field(default_factory=TriggerControlCfg)
    """Trigger control configuration."""

    threshold_cfgs: list[ThresholdTriggerCfg] = field(default_factory=list)
    """Threshold trigger configurations."""

    time_over_threshold_cfgs: list[TimeOverThresholdTriggerCfg] = field(
        default_factory=list
    )
    """Time-over-threshold trigger configurations."""

    waveforms: list[npt.NDArray[np.uint16]] = field(default_factory=list)
    """Captured ADC waveforms as unsigned 16-bit integer arrays."""