from pathlib import Path

import pytest
import pytest_mock
import typer
from typer.testing import CliRunner

from tests.constants import CLI_BLENDER_EXECUTABLE, CLI_MISSING_SPECIES_FILE, CLI_SEED
from treegen.cli.app import app, fail
from treegen.constants import BLENDER_PATH_ENVIRONMENT_VARIABLE, ERROR_EXIT_CODE
from treegen.services.build.blender_launcher import BlenderLaunchError
from treegen.services.build.build_request import BuildRequestError
from treegen.services.imaging.png_reader import PngReadError
from treegen.services.imaging.side_by_side import SideBySideError
from treegen.services.lod.lod_reducer import LodBudgetError
from treegen.services.review.silhouette_score import SilhouetteScore, SilhouetteScoreError
from treegen.services.species.species_folder import SpeciesFolder
from treegen.services.species.species_parameter_reader import SpeciesParameterError

APP = "treegen.cli.app"


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


def test_fail(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(typer.Exit) as exit_info:
        fail(ValueError("broken"))
    assert 1 == exit_info.value.exit_code
    assert "error: broken\n" == capsys.readouterr().err


@pytest.mark.parametrize(
    ("extra_arguments", "seed", "from_blend"),
    [([], 1, False), (["--seed", str(CLI_SEED), "--from-blend"], CLI_SEED, True)],
)
def test_build(
    extra_arguments: list[str],
    seed: int,
    from_blend: bool,
    runner: CliRunner,
    tmp_path: Path,
    mocker: pytest_mock.MockerFixture,
) -> None:
    validator_class = mocker.patch(f"{APP}.BuildRequestValidator")
    create_launcher = mocker.patch(f"{APP}.create_blender_launcher")
    create_launcher.return_value.launch.return_value = 3

    result = runner.invoke(
        app,
        ["build", "--species-dir", str(tmp_path), "--blender", CLI_BLENDER_EXECUTABLE, *extra_arguments],
    )

    assert 3 == result.exit_code
    validator_class.return_value.validate.assert_called_once_with(tmp_path, seed, from_blend)
    create_launcher.return_value.launch.assert_called_once_with(
        Path(CLI_BLENDER_EXECUTABLE),
        validator_class.return_value.validate.return_value,
    )


def test_build_reads_blender_from_environment(
    runner: CliRunner,
    tmp_path: Path,
    mocker: pytest_mock.MockerFixture,
) -> None:
    validator_class = mocker.patch(f"{APP}.BuildRequestValidator")
    create_launcher = mocker.patch(f"{APP}.create_blender_launcher")
    create_launcher.return_value.launch.return_value = 0

    result = runner.invoke(
        app,
        ["build", "--species-dir", str(tmp_path)],
        env={"BLENDER_PATH": CLI_BLENDER_EXECUTABLE},
    )

    assert 0 == result.exit_code
    validator_class.return_value.validate.assert_called_once_with(tmp_path, 1, False)
    create_launcher.return_value.launch.assert_called_once_with(
        Path(CLI_BLENDER_EXECUTABLE),
        validator_class.return_value.validate.return_value,
    )


def test_build_passes_no_blender_path_to_the_launcher(
    runner: CliRunner,
    tmp_path: Path,
    mocker: pytest_mock.MockerFixture,
) -> None:
    validator_class = mocker.patch(f"{APP}.BuildRequestValidator")
    create_launcher = mocker.patch(f"{APP}.create_blender_launcher")
    create_launcher.return_value.launch.return_value = 0

    result = runner.invoke(
        app,
        ["build", "--species-dir", str(tmp_path)],
        env={BLENDER_PATH_ENVIRONMENT_VARIABLE: None},
    )

    assert 0 == result.exit_code
    create_launcher.return_value.launch.assert_called_once_with(
        None,
        validator_class.return_value.validate.return_value,
    )


def test_build_reports_launch_error(runner: CliRunner, tmp_path: Path, mocker: pytest_mock.MockerFixture) -> None:
    validator_class = mocker.patch(f"{APP}.BuildRequestValidator")
    create_launcher = mocker.patch(f"{APP}.create_blender_launcher")
    create_launcher.return_value.launch.side_effect = BlenderLaunchError("cannot start Blender blender: not found")

    result = runner.invoke(
        app,
        ["build", "--species-dir", str(tmp_path), "--blender", CLI_BLENDER_EXECUTABLE],
    )

    assert ERROR_EXIT_CODE == result.exit_code
    assert "error: cannot start Blender blender: not found\n" == result.stderr
    create_launcher.return_value.launch.assert_called_once_with(
        Path(CLI_BLENDER_EXECUTABLE),
        validator_class.return_value.validate.return_value,
    )


def test_build_reports_invalid_request(runner: CliRunner, tmp_path: Path, mocker: pytest_mock.MockerFixture) -> None:
    validator_class = mocker.patch(f"{APP}.BuildRequestValidator")
    validator_class.return_value.validate.side_effect = BuildRequestError("species folder not found")
    create_launcher = mocker.patch(f"{APP}.create_blender_launcher")

    result = runner.invoke(
        app,
        ["build", "--species-dir", str(tmp_path), "--blender", CLI_BLENDER_EXECUTABLE],
    )

    assert 1 == result.exit_code
    assert "error: species folder not found\n" == result.stderr
    create_launcher.assert_not_called()


@pytest.mark.parametrize(("extra_arguments", "seed"), [([], 1), (["--seed", str(CLI_SEED)], CLI_SEED)])
def test_report(
    extra_arguments: list[str],
    seed: int,
    runner: CliRunner,
    tmp_path: Path,
    mocker: pytest_mock.MockerFixture,
) -> None:
    reader_class = mocker.patch(f"{APP}.SpeciesParameterReader")
    create_generator = mocker.patch(f"{APP}.create_tree_generator")
    create_formatter = mocker.patch(f"{APP}.create_lod_report_formatter")
    create_formatter.return_value.format.return_value = "LOD table"
    species = tmp_path / "oak.json"

    result = runner.invoke(app, ["report", str(species), *extra_arguments])

    assert 0 == result.exit_code
    assert "LOD table\n" == result.stdout
    reader_class.return_value.read_file.assert_called_once_with(species)
    create_generator.return_value.generate.assert_called_once_with(
        reader_class.return_value.read_file.return_value,
        seed,
    )
    create_formatter.return_value.format.assert_called_once_with(
        reader_class.return_value.read_file.return_value,
        create_generator.return_value.generate.return_value,
    )


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (SpeciesParameterError("trunk", "missing"), "error: trunk: missing\n"),
        (LodBudgetError("too many triangles"), "error: too many triangles\n"),
    ],
)
def test_report_reports_errors(
    error: Exception,
    message: str,
    runner: CliRunner,
    tmp_path: Path,
    mocker: pytest_mock.MockerFixture,
) -> None:
    reader_class = mocker.patch(f"{APP}.SpeciesParameterReader")
    create_generator = mocker.patch(f"{APP}.create_tree_generator")
    create_generator.return_value.generate.side_effect = error
    create_formatter = mocker.patch(f"{APP}.create_lod_report_formatter")

    result = runner.invoke(app, ["report", str(tmp_path / "oak.json")])

    assert 1 == result.exit_code
    assert message == result.stderr
    reader_class.return_value.read_file.assert_called_once_with(tmp_path / "oak.json")
    create_formatter.assert_not_called()


@pytest.mark.parametrize(
    "error",
    [
        FileNotFoundError(2, "No such file or directory", CLI_MISSING_SPECIES_FILE),
        PermissionError(13, "Permission denied", CLI_MISSING_SPECIES_FILE),
    ],
)
def test_report_reports_an_unreadable_file(
    error: OSError,
    runner: CliRunner,
    mocker: pytest_mock.MockerFixture,
) -> None:
    reader_class = mocker.patch(f"{APP}.SpeciesParameterReader")
    reader_class.return_value.read_file.side_effect = error
    create_generator = mocker.patch(f"{APP}.create_tree_generator")
    create_formatter = mocker.patch(f"{APP}.create_lod_report_formatter")

    result = runner.invoke(app, ["report", CLI_MISSING_SPECIES_FILE])

    assert ERROR_EXIT_CODE == result.exit_code
    assert f"error: {error}\n" == result.stderr
    assert "" == result.stdout
    assert isinstance(result.exception, SystemExit) is True
    reader_class.return_value.read_file.assert_called_once_with(Path(CLI_MISSING_SPECIES_FILE))
    create_generator.assert_not_called()
    create_formatter.assert_not_called()


def test_round_sheet(runner: CliRunner, tmp_path: Path, mocker: pytest_mock.MockerFixture) -> None:
    create_builder = mocker.patch(f"{APP}.create_round_sheet_builder")
    create_builder.return_value.build.return_value = [tmp_path / "out" / "front.png", tmp_path / "out" / "side.png"]

    result = runner.invoke(
        app,
        [
            "round-sheet",
            "--species-dir",
            str(tmp_path / "Oak"),
            "--renders",
            str(tmp_path / "renders"),
            "--out",
            str(tmp_path / "out"),
        ],
    )

    assert 0 == result.exit_code
    assert f"wrote {tmp_path / 'out' / 'front.png'}\nwrote {tmp_path / 'out' / 'side.png'}\n" == result.stdout
    create_builder.return_value.build.assert_called_once_with(
        SpeciesFolder(tmp_path / "Oak"),
        tmp_path / "renders",
        tmp_path / "out",
    )


@pytest.mark.parametrize(
    "error",
    [PngReadError("bad png"), SideBySideError("bad png"), OSError("bad png")],
)
def test_round_sheet_reports_errors(
    error: Exception,
    runner: CliRunner,
    tmp_path: Path,
    mocker: pytest_mock.MockerFixture,
) -> None:
    create_builder = mocker.patch(f"{APP}.create_round_sheet_builder")
    create_builder.return_value.build.side_effect = error

    result = runner.invoke(
        app,
        ["round-sheet", "--species-dir", str(tmp_path), "--renders", str(tmp_path), "--out", str(tmp_path)],
    )

    assert 1 == result.exit_code
    assert "error: bad png\n" == result.stderr
    assert "" == result.stdout
    create_builder.return_value.build.assert_called_once()


def test_silhouette_score(runner: CliRunner, tmp_path: Path, mocker: pytest_mock.MockerFixture) -> None:
    create_scorer = mocker.patch(f"{APP}.create_silhouette_scorer")
    create_scorer.return_value.score.return_value = [
        SilhouetteScore("structure_front", 0.8124),
        SilhouetteScore("structure_top", 1.0),
    ]

    result = runner.invoke(app, ["silhouette-score", "--species-dir", str(tmp_path), "--renders", str(tmp_path / "r")])

    assert 0 == result.exit_code
    assert ["structure_front IoU 0.812", "structure_top IoU 1.000"] == result.output.splitlines()
    create_scorer.assert_called_once()
    create_scorer.return_value.score.assert_called_once_with(SpeciesFolder(tmp_path), tmp_path / "r")


@pytest.mark.parametrize(
    "error",
    [PngReadError("bad png"), SilhouetteScoreError("both masks are empty"), OSError("unreadable")],
)
def test_silhouette_score_reports_errors(
    error: Exception, runner: CliRunner, tmp_path: Path, mocker: pytest_mock.MockerFixture
) -> None:
    create_scorer = mocker.patch(f"{APP}.create_silhouette_scorer")
    create_scorer.return_value.score.side_effect = error

    result = runner.invoke(app, ["silhouette-score", "--species-dir", str(tmp_path), "--renders", str(tmp_path)])

    assert ERROR_EXIT_CODE == result.exit_code
    assert str(error) in result.output
    create_scorer.assert_called_once()
