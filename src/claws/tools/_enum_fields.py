from enum import IntEnum
from typing import Final

from claws.definitions import ENUM_FIELD_PREFIX

_ENUM_FIELDS: Final[tuple[str, ...]] = tuple(
    f"{prefix}ST" for prefix in ENUM_FIELD_PREFIX
)
_ENUM_ALARMS: Final[tuple[str, ...]] = tuple(
    f"{prefix}SV" for prefix in ENUM_FIELD_PREFIX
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
