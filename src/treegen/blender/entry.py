import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import argparse

from treegen.constants import ARGUMENT_SEPARATOR, ERROR_EXIT_CODE
from treegen.services.build.build_request import BuildRequest, BuildRequestError, BuildRequestValidator
from treegen.services.lod.lod_reducer import LodBudgetError
from treegen.services.skeleton.skeleton_serialization import SkeletonFormatError
from treegen.services.species.species_parameter_reader import SpeciesParameterError


def script_arguments(argv: list[str]) -> list[str]:
    if ARGUMENT_SEPARATOR not in argv:
        return []
    return argv[argv.index(ARGUMENT_SEPARATOR) + 1 :]


def parse_request(argv: list[str]) -> BuildRequest:
    parser = argparse.ArgumentParser(prog="treegen.blender.entry")
    parser.add_argument("--species-dir", required=True, type=Path)
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("--from-blend", action="store_true")
    options = parser.parse_args(script_arguments(argv))
    return BuildRequestValidator().validate(options.species_dir, options.seed, options.from_blend)


def build(request: BuildRequest) -> None:
    from treegen.blender.build_tree_command import create_build_tree_command

    create_build_tree_command().run(request)


def main(argv: list[str]) -> int:
    try:
        build(parse_request(argv))
    except (BuildRequestError, SpeciesParameterError, LodBudgetError, SkeletonFormatError) as error:
        print(f"error: {error}", file=sys.stderr)
        return ERROR_EXIT_CODE
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
