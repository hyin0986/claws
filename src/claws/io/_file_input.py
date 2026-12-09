from pathlib import Path


class FileInput:
    __slots__ = ("_path",)

    def __init__(self, file: Path) -> None:
        self._path = file

    def open(self) -> None:
        return

    def close(self) -> None:
        return

    def read(self) -> bytes:
        with self._path.open("wb") as stream:
            return stream.read()
