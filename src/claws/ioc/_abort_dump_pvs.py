from dataclasses import dataclass
from datetime import datetime
from typing import Final

import numpy as np
import numpy.typing as npt
from softioc import builder
from softioc.device import ProcessDeviceSupportOut

from claws.tools import EnableWriteAccess, downsample_max

_INITIAL_TIMESTAMP: Final[str] = "NONE"


@dataclass(slots=True, frozen=True)
class AbortDumpPVs:
    timestamp: ProcessDeviceSupportOut
    waveforms: list[ProcessDeviceSupportOut]
    buffers: list[npt.NDArray[np.uint16]]

    @staticmethod
    def with_prefix(
        prefix: str,
        adcs: int,
        downsampled_size: int,
        access: EnableWriteAccess | None = None,
    ) -> "AbortDumpPVs":
        validate = access.validate_write if access is not None else None
        buffers = [
            np.zeros(downsampled_size, dtype=np.uint16) for _ in range(adcs)
        ]
        return AbortDumpPVs(
            timestamp=builder.stringOut(
                f"{prefix}:LAST_ABORT",
                initial_value=_INITIAL_TIMESTAMP,
                validate=validate,
            ),
            waveforms=[
                builder.WaveformOut(
                    f"{prefix}:ADC{adc}:WAVEFORM",
                    datatype=np.uint16,
                    initial_value=buffer,
                    validate=validate,
                )
                for adc, buffer in enumerate(buffers)
            ],
            buffers=buffers,
        )

    def set(
        self, timestamp: datetime, waveforms: list[npt.NDArray[np.uint16]]
    ) -> None:
        self.timestamp.set(timestamp.isoformat())
        for buffer, waveform, pv in zip(
            self.buffers, waveforms, self.waveforms
        ):
            downsample_max(waveform=waveform, downsampled=buffer)
            pv.set(buffer)
