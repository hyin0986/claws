from dataclasses import dataclass
from enum import IntEnum

from softioc import builder
from softioc.device import ProcessDeviceSupportOut

from claws.tools import EnableWriteAccess, enum_fields


@dataclass(slots=True, frozen=True)
class FSMPVs[StateEnum: IntEnum, RequestEnum: IntEnum]:
    state: ProcessDeviceSupportOut
    request: ProcessDeviceSupportOut

    @staticmethod
    def with_prefix(
        prefix: str,
        state_enum: type[StateEnum],
        request_enum: type[RequestEnum],
        access: EnableWriteAccess | None = None,
    ) -> "FSMPVs":
        validate = access.validate_write if access is not None else None
        return FSMPVs(
            state=builder.mbbOut(
                f"{prefix}:STATE", **enum_fields(state_enum), validate=validate
            ),
            request=builder.mbbOut(
                f"{prefix}:REQUEST",
                **enum_fields(request_enum),
                validate=validate,
            ),
        )

    def set(
        self, state: StateEnum, request: RequestEnum, process: bool = False
    ) -> None:
        self.state.set(state, process=process)
        self.request.set(request, process=process)
