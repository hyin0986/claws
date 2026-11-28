
import asyncio
from logging import getLogger
from types import TracebackType
from typing import Self

import zmq
import zmq.asyncio

from claws.data._pyrogue_cfgs import ZMQClientCfg

from ._register import Register


class AsyncRougeClientError(Exception):
    """Base exception for the asynchronous Rogue client."""


class AsyncRougeTimeoutError(AsyncRougeClientError, TimeoutError):
    """Raised when a Rogue request times out."""


def _create_req_socket(
    context: zmq.asyncio.Context, cfg: ZMQClientCfg
) -> zmq.asyncio.Socket:
    """Create binary RPC REQ socket."""

    sock = context.socket(zmq.REQ)

    sock.setsockopt(zmq.LINGER, 0)
    sock.setsockopt(zmq.REQ_RELAXED, 1)
    sock.setsockopt(zmq.REQ_CORRELATE, 1)

    sock.connect(f"tcp://{cfg.host}:{cfg.get_port()}")

    return sock


def _create_mon_socket(
    context: zmq.asyncio.Context, cfg: ZMQClientCfg
) -> zmq.asyncio.Socket:
    """Create PUB/SUB monitoring socket."""

    sock = context.socket(zmq.SUB)

    sock.setsockopt(zmq.LINGER, 0)
    sock.setsockopt(zmq.SUBSCRIBE, b"")

    sock.connect(f"tcp://{cfg.host}:{cfg.get_port()}")

    return sock


class AsyncRougeClient:
    """Asynchronous PyRogue binary RPC client."""

    def __init__(self, cfg: ZMQClientCfg) -> None:
        self._cfg = cfg
        self._context = zmq.asyncio.Context.instance()
        self._request_socket: zmq.asyncio.Socket | None = None
        self._monitor_socket: zmq.asyncio.Socket | None = None
        self._closed = False
        self._lock = asyncio.Lock()

    async def __aenter__(self) -> Self:
        return await self.connect()

    async def __aexit__(
        self,
        _exc_type: type[BaseException] | None,
        _exc_val: BaseException | None,
        _exc_tb: TracebackType | None,
    ) -> bool | None:
        await self.close()
        return False

    async def connect(self) -> Self:
        """Connect the request and monitoring sockets."""

        async with self._lock:
            if self._closed:
                raise AsyncRougeClientError("Client has been closed!")

            if self._request_socket is None:
                self._request_socket = _create_req_socket(
                    self._context, self._cfg
                )

            if self._monitor_socket is None:
                self._monitor_socket = _create_mon_socket(
                    self._context, self._cfg
                )

        return self

    async def close(self) -> None:
        """Close all client sockets."""

        async with self._lock:
            self._closed = True

            if self._request_socket is not None:
                self._request_socket.close()
                self._request_socket = None

            if self._monitor_socket is not None:
                self._monitor_socket.close()
                self._monitor_socket = None

    def _reset_request_socket(self) -> None:
        """Recreate the REQ socket after an interrupted transaction."""

        if self._request_socket is not None:
            self._request_socket.close()
            self._request_socket = None

        if not self._closed:
            self._request_socket = _create_req_socket(
                self._context, self._cfg
            )

    async def _execute_request[ValueType](
        self, payload: bytes, register: Register[ValueType]
    ) -> bytes:
        """Execute a serialized REQ/REP transaction."""

        async with self._lock:
            if self._closed or self._request_socket is None:
                raise AsyncRougeClientError("Client is not connected")

            try:
                async with asyncio.timeout(
                    self._cfg.timeout.total_seconds()
                ):
                    await self._request_socket.send(payload)
                    response: bytes = await self._request_socket.recv()

                return response

            except asyncio.CancelledError:
                self._reset_request_socket()
                raise
            except TimeoutError as exc:
                self._reset_request_socket()
                raise AsyncRougeTimeoutError(
                    f"Request timed out for {register!s}"
                ) from exc
            except zmq.ZMQError as exc:
                self._reset_request_socket()
                raise AsyncRougeClientError(
                    f"ZeroMQ communication failed for {register!s}"
                ) from exc

    async def get_value[ValueType](
        self, register: Register[ValueType]
    ) -> bytes:
        """Read a remote PyRogue node attribute."""

        payload = register.generate_get_request()

        return await self._execute_request(payload, register)

    async def set_value[ValueType](
        self, register: Register[ValueType], value: ValueType
    ) -> bytes:
        """Write a remote PyRogue node attribute."""

        payload = register.generate_set_request(value)

        return await self._execute_request(payload, register)
