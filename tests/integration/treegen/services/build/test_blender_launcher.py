from pathlib import Path

import pytest_mock

import treegen.blender
from tests.constants import BUILD_BLENDER_EXECUTABLE, BUILD_SEED
from treegen.constants import BLENDER_ENTRY_SCRIPT
from treegen.services.build.blender_launcher import create_blender_launcher
from treegen.services.build.build_request import BuildRequest
from treegen.services.species.species_folder import SpeciesFolder


def test_launch_runs_blender_with_entry_script(
    species_folder: SpeciesFolder,
    mocker: pytest_mock.MockerFixture,
) -> None:
    run = mocker.patch("treegen.services.build.blender_launcher.subprocess.run")
    run.return_value.returncode = 4
    request = BuildRequest(folder=species_folder, seed=BUILD_SEED, from_blend=True)

    assert 4 == create_blender_launcher().launch(Path(BUILD_BLENDER_EXECUTABLE), request)

    run.assert_called_once_with(
        [
            BUILD_BLENDER_EXECUTABLE,
            "-b",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(treegen.blender.__file__).resolve().parent / BLENDER_ENTRY_SCRIPT),
            "--",
            "--species-dir",
            str(species_folder.root),
            "--seed",
            str(BUILD_SEED),
            "--from-blend",
        ],
        check=False,
    )
