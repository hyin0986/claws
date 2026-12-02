from dataclasses import dataclass, fields, replace
from typing import Final

import numpy as np
import numpy.typing as npt

from ._register import Register
from ._unpacker import UnpackNumpyArray, UnpackIntEnum, Access


###############################################################################
# Unpackers
###############################################################################
_UNPACK_WAVEFORM_UINT16: UnpackNumpyArray = UnpackNumpyArray(
    expected_dtype=np.uint16, expected_size=None
)

###############################################################################
# Waveform registers
###############################################################################
WAVEFORM_REGISTER: Register[npt.NDArray[np.uint16]] = Register(
    access=Access.RO,
    path="WaveformData",
    unpacker=_UNPACK_WAVEFORM_UINT16,
)
