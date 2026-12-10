import numpy as np
import numpy.typing as npt


def downsample_max[T: np.number](
    waveform: npt.NDArray[T],
    downsampled: npt.NDArray[T],
) -> npt.NDArray[T]:
    """Downsample a waveform using maximum reduction.

    Parameters
    ----------
    waveform : numpy.ndarray
        Input waveform.
    downsampled : numpy.ndarray
        Preallocated output array.

    Returns
    -------
    numpy.ndarray
        Downsampled waveform.
    """
    assert waveform.ndim == 1
    assert downsampled.ndim == 1
    assert downsampled.size > 0
    assert waveform.size >= downsampled.size

    factor = waveform.size // downsampled.size
    offset = waveform.size % downsampled.size

    downsampled[0] = waveform[: factor + offset].max()

    blocks = waveform[factor + offset :].reshape(-1, factor)
    np.max(blocks, axis=1, out=downsampled[1:])

    return downsampled
