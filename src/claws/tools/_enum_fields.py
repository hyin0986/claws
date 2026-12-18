from enum import IntEnum
from typing import Final

from softioc import alarm

_MAX_ENUM_ENTRIES: Final[int] = 16
_VALID_SEVERITIES: Final[tuple[int, ...]] = (
    alarm.NO_ALARM,
    alarm.MINOR_ALARM,
    alarm.MAJOR_ALARM,
    alarm.INVALID_ALARM,
)


def enum_options[T: IntEnum](
    enum_type: type[T],
    severity_map: dict[T, int] | None = None,
) -> tuple[tuple[str, int], ...]:
    entries = list(enum_type)
    values = [entry.value for entry in entries]

    assert values == list(range(len(entries))), (
        "MBBI/O must have value definitions! "
        f"{enum_type.__name__} does not satisfy the requirements!"
    )

    assert len(entries) <= _MAX_ENUM_ENTRIES, (
        f"{enum_type.__name__} has more than {_MAX_ENUM_ENTRIES} entries!"
    )

    severities = severity_map if severity_map is not None else {}
    assert all(
        severity in _VALID_SEVERITIES for severity in severities.values()
    ), f"Given severity map contains invalid severity, got: '{severity_map}'!"

    return tuple(
        (entry.name, severities.get(entry, alarm.NO_ALARM))
        for entry in entries
    )
