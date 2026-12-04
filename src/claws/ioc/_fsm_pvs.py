from dataclasses import dataclass

from softioc import builder
from softioc.device import ProcessDeviceSupportOut

from claws.fsm._fsm import RequestEnum, StateEnum

from ._tools import (
    EnableWriteAccess,
    enum_fields,
)


@dataclass(slots=True, frozen=True)
class FSMPVs:
    state: ProcessDeviceSupportOut
    request: ProcessDeviceSupportOut

    @staticmethod
    def with_prefix(
        prefix: str, access: EnableWriteAccess | None = None
    ) -> "FSMPVs":
        validate = access.validate_write if access is not None else None
        return FSMPVs(
            state=builder.mbbOut(
                f"{prefix}:STATE", **enum_fields(StateEnum), validate=validate
            ),
            request=builder.mbbOut(
                f"{prefix}:REQUEST",
                **enum_fields(RequestEnum),
                validate=validate,
            ),
        )

    def set(
        self, state: StateEnum, request: RequestEnum, process: bool = False
    ) -> None:
        self.state.set(state, process=process)
        self.request.set(request, process=process)
