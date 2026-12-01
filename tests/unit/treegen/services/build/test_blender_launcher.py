import re
from pathlib import Path

import pytest
import pytest_mock

import treegen.blender
from tests.constants import BUILD_BLENDER_EXECUTABLE, BUILD_ENTRY_SCRIPT, BUILD_SEED
from treegen.services.build.blender_launcher import (
    BlenderLauncher,
    BlenderLaunchError,
    create_blender_launcher,
    run_command,
)
from treegen.services.build.build_request import BuildRequest
from treegen.services.species.species_folder import SpeciesFolder

LAUNCHER = "treegen.services.build.blender_launcher.BlenderLauncher"


@pytest.fixture
def build_request(species_folder: SpeciesFolder) -> BuildRequest:
    return BuildRequest(folder=species_folder, seed=BUILD_SEED, from_blend=False)


def test_run_command(mocker: pytest_mock.MockerFixture) -> None:
    run = mocker.patch("treegen.services.build.blender_launcher.subprocess.run")
    run.return_value.returncode = 3
    assert 3 == run_command(["blender", "-b"])
    run.assert_called_once_with(["blender", "-b"], check=False)


def test_launch(build_request: BuildRequest, mocker: pytest_mock.MockerFixture) -> None:
    runner = mocker.MagicMock(return_value=5)
    command = mocker.patch(f"{LAUNCHER}.command", return_value=["blender"])
    blender = Path(BUILD_BLENDER_EXECUTABLE)

    assert 5 == BlenderLauncher(Path(BUILD_ENTRY_SCRIPT), runner).launch(blender, build_request)

    command.assert_called_once_with(blender, build_request)
    runner.assert_called_once_with(["blender"])


def test_launch_rejects_a_missing_blender_path(build_request: BuildRequest, mocker: pytest_mock.MockerFixture) -> None:
    runner = mocker.MagicMock()
    command = mocker.patch(f"{LAUNCHER}.command")

    with pytest.raises(BlenderLaunchError, match="Blender executable not set: pass --blender or set BLENDER_PATH"):
        BlenderLauncher(Path(BUILD_ENTRY_SCRIPT), runner).launch(None, build_request)

    command.assert_not_called()
    runner.assert_not_called()


def test_launch_reports_a_blender_that_cannot_start(
    build_request: BuildRequest,
    mocker: pytest_mock.MockerFixture,
) -> None:
    error = FileNotFoundError(2, "No such file or directory")
    runner = mocker.MagicMock(side_effect=error)
    command = mocker.patch(f"{LAUNCHER}.command", return_value=["blender"])
    blender = Path(BUILD_BLENDER_EXECUTABLE)

    with pytest.raises(
        BlenderLaunchError, match=re.escape(f"cannot start Blender {blender}: No such file or directory")
    ) as raised:
        BlenderLauncher(Path(BUILD_ENTRY_SCRIPT), runner).launch(blender, build_request)

    assert error is raised.value.__cause__
    command.assert_called_once_with(blender, build_request)
    runner.assert_called_once_with(["blender"])


def test_command(build_request: BuildRequest, mocker: pytest_mock.MockerFixture) -> None:
    script_arguments = mocker.patch(f"{LAUNCHER}._script_arguments", return_value=["--seed", "42"])
    launcher = BlenderLauncher(Path(BUILD_ENTRY_SCRIPT), mocker.MagicMock())

    expected = [
        BUILD_BLENDER_EXECUTABLE,
        "-b",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
        BUILD_ENTRY_SCRIPT,
        "--",
        "--seed",
        "42",
    ]
    assert expected == launcher.command(Path(BUILD_BLENDER_EXECUTABLE), build_request)
    script_arguments.assert_called_once_with(build_request)


@pytest.mark.parametrize(("from_blend", "extra"), [(False, []), (True, ["--from-blend"])])
def test_script_arguments(from_blend: bool, extra: list[str], species_folder: SpeciesFolder) -> None:
    request = BuildRequest(folder=species_folder, seed=BUILD_SEED, from_blend=from_blend)
    expected = ["--species-dir", str(species_folder.root), "--seed", str(BUILD_SEED), *extra]
    assert expected == BlenderLauncher._script_arguments(request)


def test_create_blender_launcher(mocker: pytest_mock.MockerFixture) -> None:
    launcher_class = mocker.patch(LAUNCHER)
    expected_script = Path(treegen.blender.__file__).resolve().parent / BUILD_ENTRY_SCRIPT
    assert launcher_class.return_value == create_blender_launcher()
    launcher_class.assert_called_once_with(expected_script, run_command)
