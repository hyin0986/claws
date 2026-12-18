from dataclasses import dataclass, fields, replace
from typing import Self

from ._register import Register


@dataclass(slots=True, frozen=True)
class RegisterGroup:
    """Base class for groups of PyRogue register definitions.

    Provides functionality for creating register groups with prefixed
    device-tree paths.
    """

    @classmethod
    def with_parent_path(cls, parent: str) -> Self:
        """Create a register group with a parent device path.

        Parameters
        ----------
        parent : str
            Parent path in the PyRogue device tree.

        Returns
        -------
        Self
            Register group with prefixed register paths.
        """
        registers = cls()
        register_fields = fields(registers)

        assert all(
            isinstance(getattr(registers, item.name), Register)
            for item in register_fields
        ), f"All fields of {cls.__name__} must be Register instances."

        return cls(
            **{
                item.name: replace(
                    register := getattr(registers, item.name),
                    path=f"{parent}.{register.path}" if parent else register.path,
                )
                for item in register_fields
            }
        )
