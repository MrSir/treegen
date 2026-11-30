from pathlib import Path

import pytest
import pytest_mock

from tests.constants import ENTRY_SEED
from treegen.blender.entry import main
from treegen.services.build.build_request import BuildRequest
from treegen.services.species.species_folder import SpeciesFolder


def test_main_builds_validated_request(species_folder: SpeciesFolder, mocker: pytest_mock.MockerFixture) -> None:
    build = mocker.patch("treegen.blender.entry.build")
    argv = [
        "blender",
        "--python",
        "entry.py",
        "--",
        "--species-dir",
        str(species_folder.root),
        "--seed",
        str(ENTRY_SEED),
    ]

    assert 0 == main(argv)

    build.assert_called_once_with(
        BuildRequest(folder=SpeciesFolder(species_folder.root.resolve()), seed=ENTRY_SEED, from_blend=False),
    )


def test_main_reports_invalid_request(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    mocker: pytest_mock.MockerFixture,
) -> None:
    build = mocker.patch("treegen.blender.entry.build")
    missing = tmp_path / "Missing"

    assert 1 == main(["blender", "--", "--species-dir", str(missing), "--seed", str(ENTRY_SEED)])

    assert f"error: species folder not found: {missing.resolve()}\n" == capsys.readouterr().err
    build.assert_not_called()
