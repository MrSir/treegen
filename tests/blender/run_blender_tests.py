import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True

BLENDER_TESTS_DIR = Path(__file__).resolve().parent
TOOL_DIR = BLENDER_TESTS_DIR.parents[1]
SOURCE_DIR = TOOL_DIR / "src"
ARGUMENT_SEPARATOR = "--"
DEPRECATIONS_AS_ERRORS = "error::DeprecationWarning"
DISABLED_FAULTHANDLER = "no:faulthandler"


class BlenderTestRunner:
    def __init__(self, tests_dir: Path, tool_dir: Path, source_dir: Path) -> None:
        self._tests_dir = tests_dir
        self._tool_dir = tool_dir
        self._source_dir = source_dir

    def run(self, options: argparse.Namespace) -> int:
        self._extend_path(options.site_packages)
        import pytest

        return int(pytest.main(self.pytest_arguments(options)))

    def pytest_arguments(self, options: argparse.Namespace) -> list[str]:
        arguments = [str(self._tests_dir), "-p", "no:cacheprovider", "--rootdir", str(self._tool_dir)]
        arguments += ["-W", DEPRECATIONS_AS_ERRORS, "-p", DISABLED_FAULTHANDLER]
        arguments += ["--junitxml", options.junitxml] if options.junitxml else []
        arguments += ["--basetemp", options.basetemp] if options.basetemp else []
        return arguments

    def _extend_path(self, site_packages: str | None) -> None:
        folders = [str(self._tool_dir), str(self._source_dir)] + ([site_packages] if site_packages else [])
        for folder in folders:
            sys.path.insert(0, folder)


def parse_arguments(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="run_blender_tests.py", description="Run the treegen Blender smoke tests.")
    parser.add_argument("--site-packages", help="Folder with pytest installed for Blender's Python")
    parser.add_argument("--junitxml", help="JUnit report path")
    parser.add_argument("--basetemp", help="Folder for pytest's temporary files")
    if ARGUMENT_SEPARATOR not in argv:
        return parser.parse_args([])
    return parser.parse_args(argv[argv.index(ARGUMENT_SEPARATOR) + 1 :])


def main(argv: list[str]) -> int:
    return BlenderTestRunner(BLENDER_TESTS_DIR, TOOL_DIR, SOURCE_DIR).run(parse_arguments(argv))


if __name__ == "__main__":
    sys.exit(main(sys.argv))
