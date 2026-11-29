"""Asynchronous PyRogue binary REQ client.

Provides asynchronous communication with a PyRogue server using ZeroMQ
REQ/REP for register access.
"""

import asyncio
from logging import getLogger
from types import TracebackType
from typing import Self

import zmq
import zmq.asyncio

from claws.data._pyrogue_cfgs import ZMQClientCfg
from claws.errors import AsyncRougeREQError, AsyncRougeTimeoutError

from ._register import Register

_LOG = getLogger(__name__)


def _create_req_socket(
    context: zmq.asyncio.Context, cfg: ZMQClientCfg
) -> zmq.asyncio.Socket:
    """Create a ZeroMQ REQ socket for binary RPC communication.

    Parameters
    ----------
    context : zmq.asyncio.Context
        ZeroMQ asynchronous context.
    cfg : ZMQClientCfg
        Client connection configuration.

    Returns
    -------
    zmq.asyncio.Socket
        Connected REQ socket configured for relaxed requests and
        request correlation.
    """
    sock = context.socket(zmq.REQ)

    sock.setsockopt(zmq.LINGER, 0)
    sock.setsockopt(zmq.REQ_RELAXED, 1)
    sock.setsockopt(zmq.REQ_CORRELATE, 1)

    sock.connect(f"tcp://{cfg.host}:{cfg.get_port()}")

    return sock


class AsyncRogueREQClient:
    """Asynchronous PyRogue binary REQ client.

    Provides asynchronous register access through ZeroMQ REQ/REP
    communication.

    Parameters
    ----------
    cfg : ZMQClientCfg
        Client connection and timeout configuration.
    max_consecutive_failures : int, default=3
        Number of consecutive communication failures tolerated before
        the client is marked as disconnected.

    Notes
    -----
    Register requests are serialized using an asyncio lock because
    a ZeroMQ REQ socket permits only one outstanding request at a time.

    The request socket is recreated after interrupted transactions
    to restore the REQ send/receive state.

    The connection status is updated based on successful and failed
    register requests. A successful request marks the client as
    connected and resets the consecutive failure counter. Reaching
    the configured failure threshold marks it as disconnected.

    Creating a ZeroMQ socket does not establish that the remote server
    is reachable. The client is therefore marked as connected only
    after a successful register request.

    The client supports asynchronous context management.
    """

    def __init__(
        self,
        cfg: ZMQClientCfg,
    ) -> None:
        """Initialize the client without establishing a connection.

        Parameters
        ----------
        cfg : ZMQClientCfg
            Client connection configuration.

        Raises
        ------
        ValueError
            If ``max_consecutive_failures`` is less than one.
        """
        self._cfg = cfg
        self._consecutive_failures = 0

        self._context = zmq.asyncio.Context.instance()
        self._request_socket: zmq.asyncio.Socket | None = None

        self._closed = False
        self._is_connected = False
        self._lock = asyncio.Lock()

    @property
    def is_connected(self) -> bool:
        """Whether the client has successfully communicated with the server.

        Returns
        -------
        bool
            True if the most recent communication history indicates
            that the server is reachable; otherwise, False.
        """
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
                raise AsyncRougeREQError("Client has been closed!")

            if self._request_socket is None:
                self._request_socket = _create_req_socket(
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

    def _record_success(self) -> None:
        """Record a successful register request.

        Resets the consecutive failure counter and marks the client
        as connected.
        """
        self._consecutive_failures = 0
        self._is_connected = True

    def _record_failure(self) -> None:
        """Record a failed register request.

        Increments the consecutive failure counter. The client is
        marked as disconnected once the configured failure threshold
        is reached.
        """
        self._consecutive_failures += (
            1
            if self._consecutive_failures < self._cfg.max_consecutive_failures
            else 0
        )

        if (
            self._is_connected
            and self._consecutive_failures
            >= self._cfg.max_consecutive_failures
        ):
            self._is_connected = False
            _LOG.warning(
                "PyRogue server marked as disconnected after %d "
                "consecutive communication failures",
                self._consecutive_failures,
            )

    def _reset_request_socket(self) -> None:
        """Recreate the REQ socket after an interrupted transaction.

        Resets the request socket to restore the REQ send/receive state.
        A new socket is created unless the client has been closed.
        """
        if self._request_socket is not None:
            self._request_socket.close()
            self._request_socket = None

        if not self._closed:
            self._request_socket = _create_req_socket(self._context, self._cfg)

    async def _execute_request[ValueType](
        self, payload: bytes, register: Register[ValueType]
    ) -> bytes:
        """Execute a serialized REQ/REP transaction.

        Parameters
        ----------
        payload : bytes
            Serialized register request.
        register : Register[ValueType]
            Register associated with the request.

        Returns
        -------
        bytes
            Serialized server response.

        Raises
        ------
        AsyncRougeREQError
            If the client is not connected or ZeroMQ communication fails.
        AsyncRougeTimeoutError
            If the request exceeds the configured timeout.
        asyncio.CancelledError
            If the calling task is cancelled.
        """
        async with self._lock:
            if self._closed or self._request_socket is None:
                raise AsyncRougeREQError("Client is not connected")

            try:
                async with asyncio.timeout(self._cfg.timeout.total_seconds()):
                    await self._request_socket.send(payload)
                    response: bytes = await self._request_socket.recv()

                self._record_success()
                return response

            except asyncio.CancelledError:
                self._reset_request_socket()
                raise

            except TimeoutError as error:
                self._record_failure()
                self._reset_request_socket()

                raise AsyncRougeTimeoutError(
                    f"Request timed out for {register!s}"
                ) from error

            except zmq.ZMQError as error:
                self._record_failure()
                self._reset_request_socket()

                raise AsyncRougeREQError(
                    f"ZeroMQ communication failed for {register!s}"
                ) from error

    async def get_value[ValueType](
        self, register: Register[ValueType]
    ) -> bytes:
        """Read a remote PyRogue register value.

        Parameters
        ----------
        register : Register[ValueType]
            Register to read.

        Returns
        -------
        bytes
            Serialized server response.

        Notes
        -----
        A failed request contributes to the consecutive communication
        failure counter.
        """
        return await self._execute_request(
            register.generate_get_request(),
            register,
        )

    async def set_value[ValueType](
        self, register: Register[ValueType], value: ValueType
    ) -> bytes:
        """Write a value to a remote PyRogue register.

        Parameters
        ----------
        register : Register[ValueType]
            Register to write.
        value : ValueType
            Value to write.

        Returns
        -------
        bytes
            Serialized server response.

        Notes
        -----
        A failed request contributes to the consecutive communication
        failure counter.
        """
        return await self._execute_request(
            register.generate_set_request(value),
            register,
        )
