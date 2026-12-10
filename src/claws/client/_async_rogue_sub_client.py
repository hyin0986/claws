"""Asynchronous PyRogue ZeroMQ SUB client.

Receives asynchronous variable updates from a PyRogue server.
"""

import asyncio
from logging import getLogger
from types import TracebackType
from typing import Any, Self, cast

import zmq
import zmq.asyncio

from claws.data._pyrogue_cfgs import ZMQClientCfg
from claws.errors import AsyncRogueSUBError

from ._register import Register
from ._subscription_protocol import (
    SubResponse,
    SubscriptionProtocol,
    SubStatus,
)

_LOG = getLogger(__name__)


def _create_sub_socket(
    context: zmq.asyncio.Context,
    cfg: ZMQClientCfg,
) -> zmq.asyncio.Socket:
    """Create and connect a ZeroMQ SUB socket.

    Parameters
    ----------
    context : zmq.asyncio.Context
        ZeroMQ asynchronous context.
    cfg : ZMQClientCfg
        Client connection configuration.

    Returns
    -------
    zmq.asyncio.Socket
        Connected SUB socket subscribed to all messages.
    """
    sock = context.socket(zmq.SUB)
    sock.setsockopt(zmq.LINGER, 0)
    sock.setsockopt(zmq.SUBSCRIBE, b"")
    sock.connect(f"tcp://{cfg.host}:{cfg.port}")

    return sock


class AsyncRogueSUBClient:
    """Asynchronous PyRogue ZeroMQ subscription client.

    Receives published register updates and dispatches them to
    their corresponding subscriptions.

    Supports heterogeneous register types within a single client.

    Parameters
    ----------
    cfg : ZMQClientCfg
        Client connection configuration.
    subs : dict[Register[Any], SubscriptionProtocol[Any]]
        Register-to-subscription mapping.
    """

    def __init__(
        self,
        cfg: ZMQClientCfg,
        subs: dict[
            Register[Any],
            SubscriptionProtocol[Any],
        ],
    ) -> None:
        self._cfg = cfg

        # Erase individual subscription types at the dispatch boundary.
        self._subscriptions: dict[str, SubscriptionProtocol[object]] = {
            reg.path: cast(SubscriptionProtocol[object], sub)
            for reg, sub in subs.items()
        }

        self._context = zmq.asyncio.Context.instance()
        self._sub_socket: zmq.asyncio.Socket | None = None

        self._listen_task: asyncio.Task[None] | None = None

        self._closed = False
        self._is_connected = False
        self._lock = asyncio.Lock()

    @property
    def is_connected(self) -> bool:
        """Whether the client has received a subscription update.

        Returns
        -------
        bool
            True if an update has been received, otherwise False.
        """
        return self._is_connected

    async def __aenter__(self) -> Self:
        """Connect the client when entering an asynchronous context.

        Returns
        -------
        Self
            Initialized and connected client instance.
        """
        return await self.connect()

    async def __aexit__(
        self,
        _exc_type: type[BaseException] | None,
        _exc_val: BaseException | None,
        _exc_tb: TracebackType | None,
    ) -> bool:
        """Close the client when leaving an asynchronous context.

        Returns
        -------
        bool
            False to propagate any exception from the context.
        """
        await self.close()
        return False

    async def connect(self) -> Self:
        """Create the SUB socket and start the listener.

        Returns
        -------
        Self
            Initialized client instance.

        Raises
        ------
        AsyncRogueSUBError
            If the client has already been closed.
        """
        async with self._lock:
            if self._closed:
                raise AsyncRogueSUBError("Client has been closed!")

            if self._sub_socket is None:
                self._sub_socket = _create_sub_socket(
                    self._context,
                    self._cfg,
                )

            if self._listen_task is None or self._listen_task.done():
                self._listen_task = asyncio.create_task(
                    self._listen(),
                    name="pyrogue-sub-listener",
                )

        return self

    async def _spawn_tasks(
        self,
        updates: dict[str, SubResponse[object]],
    ) -> None:
        """Dispatch register updates to their subscriptions.

        Parameters
        ----------
        updates : dict[str, SubResponse[object]]
            Received register updates indexed by register path.
        """
        for path, value in updates.items():
            callback = self._subscriptions.get(path)

            if callback is None:
                continue

            try:
                response = SubResponse(
                    value=value.value,
                    valueDisp=value.valueDisp,
                    disp=value.disp,
                    status=value.status,
                    severity=value.severity,
                )
            except Exception:  # noqa: BLE001
                _LOG.exception(
                    "Failed to convert SUB response: %s!",
                    value,
                )
                continue

            await self._update_subscription(path, response, callback)

    async def _event_loop(self) -> None:
        """Receive and dispatch published register updates."""
        assert self._sub_socket is not None

        while not self._closed:
            try:
                updates = await self._sub_socket.recv_pyobj()
                if not isinstance(updates, dict):
                    _LOG.warning(
                        "Unexpected SUB message type: %s",
                        type(updates).__name__,
                    )
                    continue

                print(updates)

                self._is_connected = True
                updates = {
                    path: value
                    for path, value in updates.items()
                    if path in self._subscriptions
                }
                if len(updates) != 0:
                    await self._spawn_tasks(
                        cast(dict[str, SubResponse[object]], updates)
                    )
            except zmq.ZMQError:
                if not self._closed:
                    _LOG.exception("SUB socket failed")
                    self._is_connected = False
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001
                _LOG.exception("Unexpected SUB listener failure")
                self._is_connected = False

    async def _listen(self) -> None:
        """Receive and dispatch published register updates.

        The listener runs until the client is closed or a fatal
        socket or processing error occurs.
        """
        await self._event_loop()

    async def _update_subscription(
        self,
        path: str,
        value: SubResponse[object],
        callback: SubscriptionProtocol[object],
    ) -> None:
        """Update a register subscription.

        Parameters
        ----------
        path : str
            Full register path.
        value : SubResponse[object]
            Received register response.
        callback : SubscriptionProtocol[object]
            Subscription receiving the update.

        Notes
        -----
        Updates the subscription status to CONNECTED on success
        or ERROR if an ``Exception`` occurs.
        """
        try:
            await callback.update(value)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001
            _LOG.exception(
                "Failed to update '%s' with value '%s'!",
                path,
                value,
            )
            await callback.update_status(SubStatus.ERROR)

    async def close(self) -> None:
        """Stop the listener and close the SUB socket.

        The client cannot be reconnected after closing.
        """
        async with self._lock:
            if self._closed:
                return

            self._closed = True
            self._is_connected = False

            task = self._listen_task
            self._listen_task = None

            if task is not None:
                task.cancel()

            if self._sub_socket is not None:
                self._sub_socket.close(linger=0)
                self._sub_socket = None

        if task is not None:
            await asyncio.gather(task, return_exceptions=True)
