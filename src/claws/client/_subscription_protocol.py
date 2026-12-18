"""Protocols and data structures for subscription updates.

Defines subscription status values, response data, and the protocol
implemented by subscription handlers.
"""

from dataclasses import dataclass
from enum import IntEnum
from typing import Protocol


class SubStatus(IntEnum):
    """Connection status of a subscription."""

    CONNECTED = 0
    """Subscription is connected."""

    DISCONNECTED = 1
    """Subscription is disconnected."""

    ERROR = 2
    """Subscription encountered an error."""


@dataclass(slots=True, frozen=True)
class SubResponse[T]:
    """Data received from a subscription update.

    Parameters
    ----------
    value : T
        Received and unpacked subscription value.
    valueDisp : str
        Display representation of the received value.
    disp : str
        Display representation associated with the subscription.
    status : str
        Subscription status information.
    severity : str
        Severity associated with the subscription update.
    """

    value: T
    valueDisp: str
    disp: str
    status: str
    severity: str


class SubscriptionProtocol[ValueType](Protocol):
    """Protocol for handling subscription updates.

    Defines the asynchronous interface implemented by subscription handlers.
    """

    async def update(self, response: SubResponse[ValueType]) -> None:
        """Handle a received subscription value.

        Parameters
        ----------
        response : SubResponse[ValueType]
            Received subscription response.
        """
        ...

    async def update_status(self, status: SubStatus) -> None:
        """Handle a subscription connection status change.

        Parameters
        ----------
        status : SubStatus
            New subscription connection status.
        """
        ...