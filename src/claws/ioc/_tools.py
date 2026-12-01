from enum import IntEnum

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
