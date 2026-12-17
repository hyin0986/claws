from dataclasses import dataclass, field

import numpy as np
import numpy.typing as npt

from claws import __version__ as VERSION

from ._trigger_cfg import (
    ThresholdTriggerCfg,
    TimeOverThresholdTriggerCfg,
    TriggerControlCfg,
)
from ._versions import Versions


@dataclass(slots=True)
class AbortDump:
    versions: Versions = field(default_factory=Versions)
    trigger_ctrl: TriggerControlCfg = field(default_factory=TriggerControlCfg)
    threshold_cfgs: list[ThresholdTriggerCfg] = field(default_factory=list)
    time_over_threshold_cfgs: list[TimeOverThresholdTriggerCfg] = field(
        default_factory=list
    )
    waveforms: list[npt.NDArray[np.uint16]] = field(default_factory=list)
