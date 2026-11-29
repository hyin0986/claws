"""Asynchronous PyRogue binary REQ client.

Provides asynchronous communication with a PyRogue server using ZeroMQ
SUB for register monitoring.
"""

import asyncio
from logging import getLogger
from types import TracebackType
from typing import Self
from dataclasses import dataclass

import zmq
import zmq.asyncio

from claws.data._pyrogue_cfgs import ZMQClientCfg
from claws.errors import AsyncRougeSUBError, AsyncRougeTimeoutError

from ._register import Register
from ._unpacker import UnpackProtocol
from ._subscription_protocol import SubscriptionProtocol

_LOG = getLogger(__name__)


def _create_sub_socket(
    context: zmq.asyncio.Context, cfg: ZMQClientCfg
) -> zmq.asyncio.Socket:
    """Create a ZeroMQ SUB socket for monitoring communication.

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


@dataclass(slots=True, frozen=True)
class SubScriptionCfg[T]:
    unpacker: UnpackProtocol[T]
    subscription: SubscriptionProtocol[T]

    async def update(self, raw: bytes) -> None:
        value = self.unpacker.unpack(raw)
        await self.subscription.update(value)


class AsyncRogueSUBClient:
    def __init__(
        self,
        cfg: ZMQClientCfg,
    ) -> None:
        self._cfg = cfg
        self._subscriptions: dict[str, SubscriptionProtocol] = {}
        self._consecutive_failures = 0

        self._context = zmq.asyncio.Context.instance()
        self._request_socket: zmq.asyncio.Socket | None = None

        self._closed = False
        self._is_connected = False
        self._lock = asyncio.Lock()

    @property
    def is_connected(self) -> bool:
        return self._is_connected

    async def __aenter__(self) -> Self:
        """Connect the client when entering an asynchronous context.

        Returns
        -------
        Self
            Initialized client instance.
        """
        return await self.connect()

    async def __aexit__(
        self,
        _exc_type: type[BaseException] | None,
        _exc_val: BaseException | None,
        _exc_tb: TracebackType | None,
    ) -> bool | None:
        """Close the client when leaving an asynchronous context.

        Returns
        -------
        bool | None
            False to propagate any exception from the context.
        """
        await self.close()
        return False

    async def connect(self) -> Self:
        """Create the request socket.

        Creates the REQ socket if it does not already exist. This does
        not verify that the remote server is reachable; the connection
        status is updated after a successful register request.

        Returns
        -------
        Self
            Initialized client instance.

        Raises
        ------
        AsyncRougeREQError
            If the client has already been closed.
        """
        async with self._lock:
            if self._closed:
                raise AsyncRougeSUBError("Client has been closed!")

            if self._request_socket is None:
                self._request_socket = _create_sub_socket(
                    self._context, self._cfg
                )

        return self

    async def close(self) -> None:
        """Close the client socket and terminate the client.

        The client cannot be reconnected after closing.
        """
        async with self._lock:
            self._closed = True
            self._is_connected = False

            if self._request_socket is not None:
                self._request_socket.close()
                self._request_socket = None
