import random
from pathlib import Path

import pytest

from tests.constants import SILHOUETTE_MAX_SIDE, SILHOUETTE_SEEDS, SILHOUETTE_VIEWS, SPECIES_FOLDER_NAME
from treegen.services.imaging.png_writer import PngWriter
from treegen.services.review.silhouette_score import SilhouetteScore, create_silhouette_scorer
from treegen.services.species.species_folder import SpeciesFolder


def write_mask(path: Path, width: int, channels: int, covered: list[bool]) -> None:
    height = len(covered) // width
    rows = [
        bytes(value for pixel in covered[y * width : (y + 1) * width] for value in [0 if pixel else 255] * channels)
        for y in range(height)
    ]
    PngWriter().write(path, width, height, channels, rows)


@pytest.mark.parametrize("seed", range(SILHOUETTE_SEEDS))
def test_score_is_the_intersection_over_union_in_either_order(seed: int, tmp_path: Path) -> None:
    values = random.Random(seed)
    width, height = values.randint(1, SILHOUETTE_MAX_SIDE), values.randint(1, SILHOUETTE_MAX_SIDE)
    first = [values.random() < 0.5 for _ in range(width * height)]
    second = [values.random() < 0.5 for _ in range(width * height)]
    first[0] = True
    channels = values.choice((1, 3, 4))
    paths = tmp_path / "first_mask.png", tmp_path / "second_mask.png"
    write_mask(paths[0], width, channels, first)
    write_mask(paths[1], width, channels, second)
    expected = sum(a and b for a, b in zip(first, second)) / sum(a or b for a, b in zip(first, second))
    scorer = create_silhouette_scorer()

    assert pytest.approx([expected, expected]) == [scorer.score_pair(*paths), scorer.score_pair(*reversed(paths))]


def test_a_species_folder_scored_against_its_own_masks_is_one(tmp_path: Path) -> None:
    folder = SpeciesFolder(tmp_path / SPECIES_FOLDER_NAME)
    folder.reference_folder.mkdir(parents=True)
    for view in SILHOUETTE_VIEWS:
        write_mask(folder.reference_folder / f"{view}_mask.png", 2, 3, [True, False])

    scores = create_silhouette_scorer().score(folder, folder.reference_folder)

    assert [SilhouetteScore(view, 1.0) for view in SILHOUETTE_VIEWS] == scores
