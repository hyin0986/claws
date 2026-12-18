"""Subscription registers and handlers"""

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
    """Return the current UTC time."""
    return datetime.now(UTC)


@dataclass
class LiveTickSub:
    """Track the reception of periodic live-tick updates.

    The subscription records the time of the most recent update and considers
    the connection alive while the update timeout has not expired.
    """

    _last_update: datetime = field(
        default_factory=_current_utc_time, init=False
    )
    timeout: timedelta = timedelta(seconds=5)
    """Maximum allowed interval between consecutive updates."""

    async def update(self, response: SubResponse[float]) -> None:
        """Record receipt of a live-tick update.

        Parameters
        ----------
        response : SubResponse[float]
            Received live-tick subscription response.
        """
        self._last_update = _current_utc_time()

    async def update_status(self, status: SubStatus) -> None:
        """Handle a subscription status update.

        Parameters
        ----------
        status : SubStatus
            New subscription status.

        Notes
        -----
        Subscription status updates are currently ignored.
        """

    def is_alive(self) -> bool:
        """Check whether live-tick updates are being received in time.

        Returns
        -------
        bool
            ``True`` if the most recent update is within the configured
            timeout; ``False`` otherwise.
        """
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
    """Receive and buffer waveform subscription updates.

    A waveform is accepted only if it is a one-dimensional NumPy array with
    dtype ``uint16`` and the previously received waveform has been consumed.
    Each accepted update is made available until retrieved or explicitly
    cleared.
    """

    _writes_enabled: Event = field(
        default_factory=lambda: Event(), init=False, repr=False
    )
    buffer: npt.NDArray[np.uint16] = field(
        default_factory=lambda: np.array([], dtype=np.uint16)
    )
    """Buffer containing the most recently accepted waveform."""

    async def update(
        self, response: SubResponse[npt.NDArray[np.uint16]]
    ) -> None:
        """Accept and buffer a waveform subscription update.

        Invalid waveforms and updates received before the previous waveform
        has been consumed are rejected.

        Parameters
        ----------
        response : SubResponse[npt.NDArray[np.uint16]]
            Received waveform subscription response.
        """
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
        """Handle a subscription status update.

        Parameters
        ----------
        status : SubStatus
            New subscription status.

        Notes
        -----
        Subscription status updates are currently ignored.
        """

    def clear_update(self) -> None:
        """Mark the buffered waveform as consumed.

        Clears the update flag without modifying the waveform buffer.
        """
        self._writes_enabled.clear()

    def has_update(self) -> bool:
        """Check whether an unconsumed waveform is available.

        Returns
        -------
        bool
            ``True`` if a waveform update is available; ``False`` otherwise.
        """
        return self._writes_enabled.is_set()

    def get_waveform(self) -> npt.NDArray[np.uint16] | None:
        """Retrieve the buffered waveform if an update is available.

        Retrieving a waveform clears the update flag, allowing the next
        subscription update to be accepted. The returned array is the
        buffered array; no copy is made.

        Returns
        -------
        npt.NDArray[np.uint16] or None
            The buffered waveform if an update is available, otherwise
            ``None``.
        """
        if not self._writes_enabled.is_set():
            return None

        tmp = self.buffer
        self._writes_enabled.clear()
        return tmp