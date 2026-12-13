from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from logging import getLogger
from threading import Event

import numpy as np
import numpy.typing as npt

from ._register import Register
from ._subscription_protocol import SubResponse, SubStatus
from ._unpacker import Access, UnpackFloat, UnpackNumpyArray

_LOG = getLogger(__name__)

###############################################################################
# Unpackers
###############################################################################
_UNPACK_WAVEFORM_UINT16: UnpackNumpyArray[np.uint16] = UnpackNumpyArray(
    expected_dtype=np.uint16, expected_size=None
)

_UNPACK_FLOAT: UnpackFloat = UnpackFloat()

###############################################################################
# Live tick: Time updated per sec
###############################################################################
LIVE_TICK_REGISTER: Register[float] = Register(
    access=Access.RO,
    path="Time",
    unpacker=_UNPACK_FLOAT,
)


def _current_utc_time() -> datetime:
    return datetime.now(UTC)


@dataclass
class LiveTickSub:
    _last_update: datetime = field(
        default_factory=_current_utc_time, init=False
    )
    timeout: timedelta = timedelta(seconds=5)

    async def update(self, response: SubResponse[float]) -> None:
        self._last_update = _current_utc_time()

    async def update_status(self, status: SubStatus) -> None:
        pass

    def is_alive(self) -> bool:
        return _current_utc_time() <= self._last_update + self.timeout


###############################################################################
# Waveform registers and subs
###############################################################################
WAVEFORM_REGISTER: Register[npt.NDArray[np.uint16]] = Register(
    access=Access.RO,
    path="WaveformData",
    unpacker=_UNPACK_WAVEFORM_UINT16,
)


@dataclass(slots=True)
class WaveformSub:
    _writes_enabled: Event = field(
        default_factory=lambda: Event(), init=False, repr=False
    )
    buffer: npt.NDArray[np.uint16] = field(
        default_factory=lambda: np.array([], dtype=np.uint16)
    )

    async def update(
        self, response: SubResponse[npt.NDArray[np.uint16]]
    ) -> None:
        if not isinstance(response.value, np.ndarray):
            _LOG.warning(
                f"Expected numpy.array, got: {type(response.value).__name__}!"
            )
            return

        if response.value.dtype != np.uint16:
            _LOG.warning(
                f"Expected numpy.array with uint16, got: {response.value.dtype}!"
            )
            return

        if response.value.ndim != 1:
            _LOG.warning(
                f"Expected numpy.array with 1 dim, got: {response.value.ndim}!"
            )
            return

        # Reject if the previous waveform hasn't been consumed.
        if self._writes_enabled.is_set():
            _LOG.warning(
                "Received Waveform before the previous one had been processed!"
            )
            return

        self.buffer = response.value
        self._writes_enabled.set()

    async def update_status(self, status: SubStatus) -> None:
        pass

    def clear_update(self) -> None:
        self._writes_enabled.clear()

    def has_update(self) -> bool:
        return self._writes_enabled.is_set()

    def get_waveform(self) -> npt.NDArray[np.uint16] | None:
        if not self._writes_enabled.is_set():
            return None

        tmp = self.buffer
        self._writes_enabled.clear()
        return tmp
