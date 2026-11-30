import runpy
import sys
from pathlib import Path

import pytest
import pytest_mock

import treegen.blender.entry
from tests.constants import ENTRY_SEED
from treegen.blender.entry import build, main, parse_request, script_arguments
from treegen.services.build.build_request import BuildRequestError
from treegen.services.lod.lod_reducer import LodBudgetError
from treegen.services.skeleton.skeleton_serialization import SkeletonFormatError
from treegen.services.species.species_parameter_reader import SpeciesParameterError

ENTRY = "treegen.blender.entry"


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        (["blender", "-b", "--python", "entry.py"], []),
        (["blender", "--python", "entry.py", "--"], []),
        (["blender", "--python", "entry.py", "--", "--seed", "3"], ["--seed", "3"]),
        (["blender", "--", "--seed", "--", "x"], ["--seed", "--", "x"]),
    ],
)
def test_script_arguments(argv: list[str], expected: list[str]) -> None:
    assert expected == script_arguments(argv)


@pytest.mark.parametrize(("flags", "from_blend"), [([], False), (["--from-blend"], True)])
def test_parse_request(flags: list[str], from_blend: bool, mocker: pytest_mock.MockerFixture) -> None:
    validator_class = mocker.patch(f"{ENTRY}.BuildRequestValidator")
    argv = ["blender", "--", "--species-dir", "/species/Oak", "--seed", str(ENTRY_SEED), *flags]

    assert validator_class.return_value.validate.return_value == parse_request(argv)

    validator_class.return_value.validate.assert_called_once_with(Path("/species/Oak"), ENTRY_SEED, from_blend)


@pytest.mark.parametrize(
    "argv",
    [
        ["blender", "--", "--seed", str(ENTRY_SEED)],
        ["blender", "--", "--species-dir", "/species/Oak"],
        ["blender", "--", "--species-dir", "/species/Oak", "--seed", "many"],
        ["blender"],
    ],
)
def test_parse_request_rejects_invalid_arguments(
    argv: list[str],
    capsys: pytest.CaptureFixture[str],
    mocker: pytest_mock.MockerFixture,
) -> None:
    validator_class = mocker.patch(f"{ENTRY}.BuildRequestValidator")
    with pytest.raises(SystemExit) as exit_info:
        parse_request(argv)
    assert 2 == exit_info.value.code
    assert "usage: treegen.blender.entry" in capsys.readouterr().err
    validator_class.assert_not_called()


def test_build(mocker: pytest_mock.MockerFixture) -> None:
    command_module = mocker.MagicMock()
    modules = mocker.patch.dict(sys.modules, {"treegen.blender.build_tree_command": command_module})
    request = mocker.MagicMock()

    build(request)

    assert command_module is modules["treegen.blender.build_tree_command"]
    command_module.create_build_tree_command.assert_called_once()
    command_module.create_build_tree_command.return_value.run.assert_called_once_with(request)


def test_main(capsys: pytest.CaptureFixture[str], mocker: pytest_mock.MockerFixture) -> None:
    parse = mocker.patch(f"{ENTRY}.parse_request")
    run_build = mocker.patch(f"{ENTRY}.build")
    argv = ["blender", "--", "--seed", "1"]

    assert 0 == main(argv)

    parse.assert_called_once_with(argv)
    run_build.assert_called_once_with(parse.return_value)
    assert "" == capsys.readouterr().err


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (BuildRequestError("seed out of range"), "error: seed out of range\n"),
        (SpeciesParameterError("trunk", "missing"), "error: trunk: missing\n"),
        (LodBudgetError("over budget"), "error: over budget\n"),
        (SkeletonFormatError("bad curve"), "error: bad curve\n"),
    ],
)
def test_main_reports_errors(
    error: Exception,
    message: str,
    capsys: pytest.CaptureFixture[str],
    mocker: pytest_mock.MockerFixture,
) -> None:
    parse = mocker.patch(f"{ENTRY}.parse_request")
    run_build = mocker.patch(f"{ENTRY}.build", side_effect=error)

    assert 1 == main(["blender"])

    parse.assert_called_once_with(["blender"])
    run_build.assert_called_once_with(parse.return_value)
    assert message == capsys.readouterr().err


def test_main_runs_as_script(capsys: pytest.CaptureFixture[str], mocker: pytest_mock.MockerFixture) -> None:
    argv = mocker.patch.object(sys, "argv", ["blender", "--", "--seed", str(ENTRY_SEED)])
    path = mocker.patch.object(sys, "path", list(sys.path))
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_path(treegen.blender.entry.__file__, run_name="__main__")
    assert 2 == exit_info.value.code
    assert "the following arguments are required: --species-dir" in capsys.readouterr().err
    assert ["--seed", str(ENTRY_SEED)] == argv[2:]
    assert str(Path(treegen.blender.entry.__file__).resolve().parents[2]) == path[0]
