from dataclasses import dataclass
from enum import IntEnum
from typing import Protocol


class SubScriptionStatus(IntEnum):
    CONNECTED = 0
    DISCONNECTED = 1
    ERROR = 2


@dataclass(slots=True, frozen=True)
class SubResponse[T]:
    value: T
    valueDisp: str
    disp: str
    status: str
    severity: str


class SubscriptionProtocol[ValueType](Protocol):
    async def update(self, value: SubResponse[ValueType]) -> None: ...

    async def update_status(self, status: SubScriptionStatus) -> None: ...
