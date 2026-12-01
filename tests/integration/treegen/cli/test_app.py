import json
from pathlib import Path

import pytest
import pytest_mock
from typer.testing import CliRunner

import treegen.blender
from tests.constants import (
    CLI_BLENDER_EXECUTABLE,
    CLI_MISSING_SPECIES_FILE,
    CLI_SEED,
    INTEGRATION_EXAMPLE_REPORT,
    INTEGRATION_EXAMPLE_SPECIES_NAME,
    INTEGRATION_MISSING_BLENDER,
    INTEGRATION_MISSING_FOLDER,
    INTEGRATION_OUTPUT_FOLDER,
    INTEGRATION_ROUND_SHEET_VIEW,
    SPECIES_FOLDER_NAME,
)
from treegen.cli.app import app
from treegen.constants import BLENDER_ENTRY_SCRIPT, BLENDER_PATH_ENVIRONMENT_VARIABLE, PNG_FILE_EXTENSION, SEED_LIMITS
from treegen.services.imaging.png_reader import PngImage, PngReader
from treegen.services.species.species_folder import SpeciesFolder


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


@pytest.mark.parametrize(
    ("extra_arguments", "seed", "extra_script_arguments"),
    [
        ([], 1, []),
        (["--seed", str(CLI_SEED), "--from-blend"], CLI_SEED, ["--from-blend"]),
    ],
)
def test_build(
    extra_arguments: list[str],
    seed: int,
    extra_script_arguments: list[str],
    runner: CliRunner,
    species_folder: SpeciesFolder,
    mocker: pytest_mock.MockerFixture,
) -> None:
    species_folder.blend_path.write_bytes(b"")
    run = mocker.patch("treegen.services.build.blender_launcher.subprocess.run")
    run.return_value.returncode = 3

    result = runner.invoke(
        app,
        ["build", "--species-dir", str(species_folder.root), "--blender", CLI_BLENDER_EXECUTABLE, *extra_arguments],
    )

    assert 3 == result.exit_code
    run.assert_called_once_with(
        [
            CLI_BLENDER_EXECUTABLE,
            "-b",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(treegen.blender.__file__).resolve().parent / BLENDER_ENTRY_SCRIPT),
            "--",
            "--species-dir",
            str(species_folder.root.resolve()),
            "--seed",
            str(seed),
            *extra_script_arguments,
        ],
        check=False,
    )


def test_build_reports_missing_parameter_file(
    runner: CliRunner,
    tmp_path: Path,
    mocker: pytest_mock.MockerFixture,
) -> None:
    run = mocker.patch("treegen.services.build.blender_launcher.subprocess.run")
    folder = SpeciesFolder(tmp_path.resolve())

    result = runner.invoke(app, ["build", "--species-dir", str(tmp_path), "--blender", CLI_BLENDER_EXECUTABLE])

    assert 1 == result.exit_code
    assert f"error: species parameter file not found: {folder.parameters_path}\n" == result.stderr
    run.assert_not_called()


@pytest.mark.parametrize(
    ("species_dir_name", "extra_arguments"),
    [
        (INTEGRATION_MISSING_FOLDER, []),
        (SPECIES_FOLDER_NAME, ["--from-blend"]),
        (SPECIES_FOLDER_NAME, [f"--seed={SEED_LIMITS[0] - 1}"]),
        (SPECIES_FOLDER_NAME, [f"--seed={SEED_LIMITS[1] + 1}"]),
    ],
)
def test_build_reports_invalid_request_without_starting_blender(
    species_dir_name: str,
    extra_arguments: list[str],
    runner: CliRunner,
    species_folder: SpeciesFolder,
    mocker: pytest_mock.MockerFixture,
) -> None:
    run = mocker.patch("treegen.services.build.blender_launcher.subprocess.run")
    species_dir = species_folder.root.parent / species_dir_name

    result = runner.invoke(
        app,
        ["build", "--species-dir", str(species_dir), "--blender", CLI_BLENDER_EXECUTABLE, *extra_arguments],
    )

    assert 1 == result.exit_code
    assert result.stderr.startswith("error: ") is True
    run.assert_not_called()


def test_build_reports_missing_blender_option(runner: CliRunner, species_folder: SpeciesFolder) -> None:
    result = runner.invoke(
        app,
        ["build", "--species-dir", str(species_folder.root)],
        env={BLENDER_PATH_ENVIRONMENT_VARIABLE: None},
    )

    assert 1 == result.exit_code
    assert result.stderr.startswith("error: ") is True


def test_build_reports_missing_blender_executable(
    runner: CliRunner,
    species_folder: SpeciesFolder,
    tmp_path: Path,
) -> None:
    blender = tmp_path / INTEGRATION_MISSING_BLENDER

    result = runner.invoke(app, ["build", "--species-dir", str(species_folder.root), "--blender", str(blender)])

    assert 1 == result.exit_code
    assert result.stderr.startswith("error: ") is True


def test_report_prints_the_recorded_example_report(runner: CliRunner, example_species_path: Path) -> None:
    result = runner.invoke(app, ["report", str(example_species_path)])

    assert (0, list(INTEGRATION_EXAMPLE_REPORT)) == (result.exit_code, result.stdout.splitlines())


def test_report(runner: CliRunner, example_species_path: Path) -> None:
    result = runner.invoke(app, ["report", str(example_species_path)])

    lines = result.stdout.splitlines()
    assert 0 == result.exit_code
    assert 6 == len(lines)
    assert lines[0].startswith(f"{INTEGRATION_EXAMPLE_SPECIES_NAME}, height ") is True
    assert lines[1].startswith("LOD    triangles   budget") is True
    assert ["LOD0", "LOD1", "LOD2", "LOD3"] == [line.split()[0] for line in lines[2:]]
    assert all(line.endswith("within budget") for line in lines[2:]) is True


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"trunk": None}, "error: trunk: missing\n"),
        ({"lod_budgets": [100, 100, 100, 100]}, "error: LOD0 needs "),
    ],
)
def test_report_reports_errors(
    changes: dict[str, object],
    message: str,
    runner: CliRunner,
    tmp_path: Path,
    example_species_path: Path,
) -> None:
    data = json.loads(example_species_path.read_text(encoding="utf-8"))
    data.update(changes)
    species = tmp_path / "broken.json"
    species.write_text(json.dumps({key: value for key, value in data.items() if value is not None}), encoding="utf-8")

    result = runner.invoke(app, ["report", str(species)])

    assert 1 == result.exit_code
    assert result.stderr.startswith(message) is True
    assert "" == result.stdout


@pytest.mark.parametrize("name", [CLI_MISSING_SPECIES_FILE, INTEGRATION_MISSING_FOLDER])
def test_report_reports_an_unreadable_path(name: str, runner: CliRunner, tmp_path: Path) -> None:
    (tmp_path / INTEGRATION_MISSING_FOLDER).mkdir()
    species = tmp_path / name

    result = runner.invoke(app, ["report", str(species)])

    assert 1 == result.exit_code
    assert result.stderr.startswith("error: [Errno ") is True
    assert result.stderr.endswith(f"{str(species)!r}\n") is True
    assert "" == result.stdout
    assert "Traceback" not in result.output


def test_round_sheet(
    runner: CliRunner,
    species_folder: SpeciesFolder,
    round_sheet_renders: Path,
    expected_round_sheet: PngImage,
) -> None:
    output = species_folder.root.parent / INTEGRATION_OUTPUT_FOLDER
    sheet = output / f"{INTEGRATION_ROUND_SHEET_VIEW}{PNG_FILE_EXTENSION}"

    result = runner.invoke(
        app,
        [
            "round-sheet",
            "--species-dir",
            str(species_folder.root),
            "--renders",
            str(round_sheet_renders),
            "--out",
            str(output),
        ],
    )

    assert 0 == result.exit_code
    assert f"wrote {sheet}\n" == result.stdout
    assert expected_round_sheet == PngReader().read(sheet)


def test_round_sheet_reports_unreadable_render(
    runner: CliRunner,
    species_folder: SpeciesFolder,
    round_sheet_renders: Path,
) -> None:
    (round_sheet_renders / f"{INTEGRATION_ROUND_SHEET_VIEW}{PNG_FILE_EXTENSION}").write_bytes(b"not a png")
    output = species_folder.root.parent / INTEGRATION_OUTPUT_FOLDER

    result = runner.invoke(
        app,
        [
            "round-sheet",
            "--species-dir",
            str(species_folder.root),
            "--renders",
            str(round_sheet_renders),
            "--out",
            str(output),
        ],
    )

    assert 1 == result.exit_code
    assert "error: not a PNG file\n" == result.stderr
    assert "" == result.stdout
