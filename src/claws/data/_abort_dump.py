from dataclasses import dataclass, field

import numpy as np
import numpy.typing as npt

from claws import __version__ as VERSION

from ._trigger_cfg import (
    ThresholdTriggerCfg,
    TimeOverThresholdTriggerCfg,
    TriggerControlCfg,
)


@dataclass(slots=True)
class AbortDump:
    sw_version: str = field(default=VERSION, kw_only=True)
    trigger_ctrl: TriggerControlCfg = field(default_factory=TriggerControlCfg)
    threshold_cfgs: list[ThresholdTriggerCfg] = field(default_factory=list)
    time_over_threshold_cfgs: list[TimeOverThresholdTriggerCfg] = field(
        default_factory=list
    )
    waveforms: list[npt.NDArray[np.int16]] = field(default_factory=list)
