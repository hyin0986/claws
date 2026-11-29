from typing import Protocol


class SubscriptionProtocol[ValueType](Protocol):
    async def update(self, value: ValueType) -> None: ...

    async def update_status(self) -> None: ...
