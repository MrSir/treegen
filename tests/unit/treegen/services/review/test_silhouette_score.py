from pathlib import Path

import pytest
import pytest_mock

from tests.constants import SPECIES_FOLDER_NAME
from treegen.services.imaging.png_reader import PngImage
from treegen.services.review.silhouette_score import (
    SilhouetteScore,
    SilhouetteScoreError,
    SilhouetteScorer,
    create_silhouette_scorer,
)
from treegen.services.species.species_folder import SpeciesFolder

SILHOUETTE_SCORE = "treegen.services.review.silhouette_score"


def image(*values: int, channels: int = 1) -> PngImage:
    return PngImage(len(values) // channels, 1, channels, (bytes(values),))


@pytest.mark.parametrize(
    ("first", "second", "iou"),
    [
        (image(0, 0, 255, 255), image(0, 0, 255, 255), 1.0),
        (image(0, 0, 255, 255), image(255, 255, 0, 0), 0.0),
        (image(0, 0, 255, 255), image(255, 0, 0, 255), 1 / 3),
        (image(127, 128), image(127, 127), 0.5),
        (image(0, 255, 255, 255, 0, 0, channels=3), image(0, 255), 1.0),
    ],
)
def test_score_pair(
    first: PngImage, second: PngImage, iou: float, tmp_path: Path, mocker: pytest_mock.MockerFixture
) -> None:
    render = tmp_path / "render_mask.png"
    render.write_bytes(b"")
    reader = mocker.MagicMock()
    reader.read.side_effect = [first, second, second, first]
    scorer = SilhouetteScorer(reader)

    assert pytest.approx([iou, iou]) == [
        scorer.score_pair(tmp_path / "reference_mask.png", render),
        scorer.score_pair(tmp_path / "reference_mask.png", render),
    ]


@pytest.mark.parametrize(
    ("first", "second", "message"),
    [
        (image(0, 0), image(0), "is 2 x 1 but"),
        (image(0), PngImage(1, 2, 1, (bytes(1), bytes(1))), "is 1 x 1 but"),
        (image(255, 128), image(255, 255), "both masks are empty"),
    ],
)
def test_score_pair_names_both_files_when_the_pair_cannot_be_scored(
    first: PngImage, second: PngImage, message: str, tmp_path: Path, mocker: pytest_mock.MockerFixture
) -> None:
    reference = tmp_path / "reference_mask.png"
    render = tmp_path / "render_mask.png"
    render.write_bytes(b"")
    reader = mocker.MagicMock()
    reader.read.side_effect = [first, second]

    with pytest.raises(SilhouetteScoreError, match=message) as error:
        SilhouetteScorer(reader).score_pair(reference, render)

    assert [True, True] == [str(reference) in str(error.value), str(render) in str(error.value)]


def test_score_pair_names_a_missing_render_mask(tmp_path: Path, mocker: pytest_mock.MockerFixture) -> None:
    reader = mocker.MagicMock()
    render = tmp_path / "structure_top_mask.png"

    with pytest.raises(SilhouetteScoreError, match="no render mask") as error:
        SilhouetteScorer(reader).score_pair(tmp_path / "reference_mask.png", render)

    assert str(render) in str(error.value)
    reader.read.assert_not_called()


def test_score_reads_only_the_reference_masks_in_alphabetical_order(
    tmp_path: Path, mocker: pytest_mock.MockerFixture
) -> None:
    folder = SpeciesFolder(tmp_path / SPECIES_FOLDER_NAME)
    folder.reference_folder.mkdir(parents=True)
    for name in ("top_mask.png", "front_mask.png", "front.png", "notes_mask.txt"):
        (folder.reference_folder / name).write_bytes(b"")
    renders = tmp_path / "renders"
    score_pair = mocker.patch(f"{SILHOUETTE_SCORE}.SilhouetteScorer.score_pair", side_effect=[0.25, 0.75])

    scores = SilhouetteScorer(mocker.MagicMock()).score(folder, renders)

    assert [SilhouetteScore("front", 0.25), SilhouetteScore("top", 0.75)] == scores
    assert [
        mocker.call(folder.reference_folder / name, renders / name) for name in ("front_mask.png", "top_mask.png")
    ] == score_pair.call_args_list


def test_score_rejects_a_reference_folder_without_masks(tmp_path: Path, mocker: pytest_mock.MockerFixture) -> None:
    folder = SpeciesFolder(tmp_path / SPECIES_FOLDER_NAME)

    with pytest.raises(SilhouetteScoreError, match="_mask.png"):
        SilhouetteScorer(mocker.MagicMock()).score(folder, tmp_path)


def test_create_silhouette_scorer(mocker: pytest_mock.MockerFixture) -> None:
    reader_class = mocker.patch(f"{SILHOUETTE_SCORE}.PngReader")
    scorer_class = mocker.patch(f"{SILHOUETTE_SCORE}.SilhouetteScorer")

    assert scorer_class.return_value == create_silhouette_scorer()
    reader_class.assert_called_once()
    scorer_class.assert_called_once_with(reader_class.return_value)
