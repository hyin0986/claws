from enum import Enum
from typing import Self


class FloatEnum(float, Enum):
    """Base class for enumerations with strictly validated float values.

    Members behave as `float` instances in arithmetic and comparisons while
    retaining `Enum` attributes (`.name`, `.value`) and lookups. Rejects
    booleans and non-numeric types at definition time.
    """

    _value_: float

    def __new__(cls, value: int | float) -> Self:
        """Create and validate a `FloatEnum` member.

        Parameters
        ----------
        value : int or float
            Numeric member value (integers are normalized to `float`).

        Returns
        -------
        Self
            Validated enum member instance.

        Raises
        ------
        TypeError
            If `value` is a `bool` or not an `int` or `float`.
        """
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(
                f"{cls.__name__} members must be int or float, "
                f"got {type(value).__name__}: {value!r}"
            )
        obj = float.__new__(cls, value)
        obj._value_ = float(value)
        return obj
