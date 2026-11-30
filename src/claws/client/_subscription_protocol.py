from typing import Protocol
from enum import IntEnum


class SubScriptionStatus(IntEnum):
    CONNECTED = 0
    DISCONNECTED = 1
    ERROR = 2


class SubscriptionProtocol[ValueType](Protocol):
    async def update(self, value: ValueType) -> None: ...

    async def update_status(self, status: SubScriptionStatus) -> None: ...
