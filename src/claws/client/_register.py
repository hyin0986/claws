import pickle
from dataclasses import dataclass

from ._unpacker import UnpackProtocol, Command, Access


@dataclass(slots=True, frozen=True)
class Register[ValueType]:
    access: Access
    path: str
    unpacker: UnpackProtocol[ValueType]
    """Converts the value"""

    def generate_get_request(self, cmd: Command = Command.VALUE) -> bytes:
        assert Access.RO in self.access, (
            "Register does not have read permission!"
        )

        return pickle.dumps(
            {
                "path": self.path,
                "attr": cmd.value,
                "args": (),
                "kwargs": {},
            }
        )

    def generate_set_request(
        self, value: ValueType, cmd: Command = Command.SET
    ) -> bytes:
        assert Access.WO in self.access, "Register does not write permission!"
        return self.unpacker.pack(self.path, cmd, value)
