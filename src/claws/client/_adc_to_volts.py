import numpy as np
import numpy.typing as npt

from claws.definitions import VoltRange, ADCRange


def adc_to_volt(
    waveform: npt.NDArray[np.uint16],
    volt_range: VoltRange = VoltRange.LV,
    out: npt.NDArray[np.float32] | None = None,
) -> npt.NDArray[np.float32]:
    if out is not None:
        assert out.shape == waveform.shape, (
            f"out.shape ({out.shape}) does not match "
            f"waveform.shape ({waveform.shape})!"
        )
        ret = out
    else:
        ret = np.empty_like(waveform, dtype=np.float32)

    midpoint = np.uint16(np.iinfo(waveform.dtype).max // 2)
    v_scale = np.float32(volt_range / (ADCRange.MAX - ADCRange.MIN))

    np.subtract(waveform, midpoint, out=ret, casting="unsafe")
    return np.multiply(ret, v_scale, out=ret)
