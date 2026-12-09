from dataclasses import dataclass, field
from threading import Event
from types import TracebackType
from typing import Self

from claws.client._subscription_protocol import (
    SubResponse,
    SubscriptionProtocol,
    SubStatus,
)


@dataclass(slots=True)
class EnableWriteAccess:
    _writes_enabled: Event = field(
        default_factory=Event, init=False, repr=False
    )

    def enable_writes(self, enabled: bool) -> None:
        if enabled:
            self._writes_enabled.set()
        else:
            self._writes_enabled.clear()

    def validate_write(self, _record=None, _value=None) -> bool:  # type: ignore
        return self._writes_enabled.is_set()


class AccessContext:
    def __init__(self, access: EnableWriteAccess):
        self._access = access

        # get current state
        self._access_granted = access.validate_write(None, None)

    def __enter__(self) -> Self:
        if not self._access_granted:
            self._access.enable_writes(True)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if not self._access_granted:
            self._access.enable_writes(False)


@dataclass
class EnableWriteWrapper[T]:
    access: EnableWriteAccess
    sub: SubscriptionProtocol[T]

    async def update(self, response: SubResponse[T]) -> None:
        with AccessContext(self.access):
            await self.sub.update(response)

    async def update_status(self, status: SubStatus) -> None:
        with AccessContext(self.access):
            await self.sub.update_status(status)

    @staticmethod
    def with_write_access(
        access: EnableWriteAccess | None, sub: SubscriptionProtocol[T]
    ) -> SubscriptionProtocol[T]:
        if access is None:
            return sub
        return EnableWriteWrapper(access, sub)
