from dataclasses import dataclass, field
from enum import IntEnum
from threading import Event
from typing import Final, Self

from claws.client._subscription_protocol import (
    SubResponse,
    SubscriptionProtocol,
    SubStatus,
)

_ENUM_FIELDS: Final[tuple[str, ...]] = (
    "ZRST",
    "ONST",
    "TWST",
    "THST",
    "FRST",
    "FVST",
    "SXST",
    "SVST",
    "EIST",
    "NIST",
    "TEST",
    "ELST",
    "TVST",
    "TTST",
    "FTST",
    "FFST",
)


def enum_fields(enum_type: type[IntEnum]) -> dict[str, str]:
    entries = list(enum_type)
    values = [entry.value for entry in entries]

    assert values == list(range(len(entries))), (
        "MBBI/O must have value definitions! "
        f"{enum_type.__name__} does not satisfy the requirements!"
    )

    assert len(entries) <= len(_ENUM_FIELDS), (
        f"{enum_type.__name__} has more then {len(_ENUM_FIELDS)} entries!"
    )

    return {_ENUM_FIELDS[entry.value]: entry.name for entry in entries}


@dataclass(slots=True)
class EnableWriteAccess:
    _writes_enabled: Event = field(
        default_factory=Event,
        init=False,
        repr=False,
    )

    def enable_writes(self, enabled: bool) -> None:
        if enabled:
            self._writes_enabled.set()
        else:
            self._writes_enabled.clear()

    def validate_write(self, _record=None, _value=None) -> bool:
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

    def __exit__(self, *_arg, **_kwargs) -> None:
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
