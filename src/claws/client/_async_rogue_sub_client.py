
"""Asynchronous PyRogue ZeroMQ SUB client.

Receives asynchronous variable updates from a PyRogue server.
"""

import asyncio
from logging import getLogger
from types import TracebackType
from typing import Self

import zmq
import zmq.asyncio

from claws.data._pyrogue_cfgs import ZMQClientCfg
from claws.errors import AsyncRougeSUBError

from ._register import Register
from ._subscription_protocol import SubscriptionProtocol, SubScriptionStatus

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
    sock.connect(f"tcp://{cfg.host}:{cfg.get_port()}")

    return sock


class AsyncRogueSUBClient[T]:
    """Asynchronous PyRogue ZeroMQ subscription client.

    Receives published register updates and dispatches them to
    their corresponding subscriptions.

    Parameters
    ----------
    cfg : ZMQClientCfg
        Client connection configuration.
    subs : dict[Register[T], SubscriptionProtocol[T]]
        Register-to-subscription mapping.
    """

    def __init__(
        self,
        cfg: ZMQClientCfg,
        subs: dict[Register[T], SubscriptionProtocol[T]],
    ) -> None:
        self._cfg = cfg

        self._subscriptions = {reg.path: sub for reg, sub in subs.items()}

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

        Parameters
        ----------
        _exc_type : type[BaseException] | None
            Exception type, if raised.
        _exc_val : BaseException | None
            Exception instance, if raised.
        _exc_tb : TracebackType | None
            Exception traceback, if raised.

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
        AsyncRougeSUBError
            If the client has already been closed.
        """
        async with self._lock:
            if self._closed:
                raise AsyncRougeSUBError("Client has been closed!")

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

    async def _listen(self) -> None:
        """Receive and dispatch published register updates.

        Decodes incoming messages and concurrently dispatches their
        register values to the corresponding subscriptions.

        The listener runs until the client is closed or a fatal
        socket or processing error occurs.
        """
        assert self._sub_socket is not None

        try:
            while not self._closed:
                updates = await self._sub_socket.recv_pyobj()

                if not isinstance(updates, dict):
                    _LOG.warning(
                        "Unexpected SUB message type: %s",
                        type(updates).__name__,
                    )
                    continue

                self._is_connected = True

                async with asyncio.TaskGroup() as tg:
                    for path, value in updates.items():
                        tg.create_task(self._update_subscription(path, value))

        except asyncio.CancelledError:
            raise
        except zmq.ZMQError:
            if not self._closed:
                _LOG.exception("SUB socket failed")
                self._is_connected = False
        except Exception:
            _LOG.exception("Unexpected SUB listener failure")
            self._is_connected = False

    async def _update_subscription(self, path: str, value: T) -> None:
        """Update a register subscription.

        Parameters
        ----------
        path : str
            Full register path.
        value : T
            Received register value.

        Notes
        -----
        Updates the subscription status to CONNECTED on success
        or ERROR if a CLAWSBaseError occurs.
        """
        sub = self._subscriptions.get(path, None)
        if sub is None:
            return

        try:
            await sub.update(value)
            await sub.update_status(SubScriptionStatus.CONNECTED)
        except Exception:
            _LOG.exception(f"Failed to update '{path}' with value '{value}'!")
            await sub.update_status(SubScriptionStatus.ERROR)

    async def close(self) -> None:
        """Stop the listener and close the SUB socket.

        Cancels the background listener task and closes the socket.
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
