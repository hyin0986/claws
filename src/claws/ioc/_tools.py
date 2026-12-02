from dataclasses import dataclass, field
from enum import IntEnum
from threading import Event

_ENUM_FIELDS: tuple[str, ...] = (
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

    def validate_write(self, record, value) -> bool:
        return self._writes_enabled.is_set()
