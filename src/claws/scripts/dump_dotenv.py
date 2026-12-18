from argparse import ArgumentParser, Namespace
from logging import getLogger
from pathlib import Path

from claws.resources.dotenvs import DEFAULT_DOTENV_PATH
from claws.tools import setup_logger

setup_logger()
_LOG = getLogger(__name__)


class _Args(Namespace):
    output: Path | None


def _writable_file(arg: str) -> Path:
    path = Path(arg)
    try:
        with path.open("w") as _:
            pass
    except OSError as err:
        raise TypeError(f"Failed to open '{arg}'!") from err

    return path


def parse_args() -> _Args:
    parser = ArgumentParser(description="Dumps the default dotenv file.")
    parser.add_argument(
        "-o",
        "--output",
        type=_writable_file,
        default=None,
        help=(
            "File path to record the dotenv content, "
            "if None the content is dumped to stdout. Default is None."
        ),
    )

    return parser.parse_args(namespace=_Args())


def main() -> None:
    args = parse_args()

    with DEFAULT_DOTENV_PATH.open("r") as file:
        content = file.read()

    if args.output is None:
        print(content)
        return

    with args.output.open("w") as output:
        output.write(content)


if __name__ == "__main__":
    main()
