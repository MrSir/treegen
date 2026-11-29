from pathlib import Path

from tests.constants import INTEGRATION_OUTPUT_FOLDER, INTEGRATION_ROUND_SHEET_VIEW
from treegen.constants import PNG_FILE_EXTENSION
from treegen.services.imaging.png_reader import PngImage, PngReader
from treegen.services.review.round_sheet import create_round_sheet_builder
from treegen.services.species.species_folder import SpeciesFolder


def test_build_writes_side_by_side_sheet_for_each_matched_render(
    species_folder: SpeciesFolder,
    round_sheet_renders: Path,
    expected_round_sheet: PngImage,
) -> None:
    output = species_folder.root.parent / INTEGRATION_OUTPUT_FOLDER / "sheets"
    sheet = output / f"{INTEGRATION_ROUND_SHEET_VIEW}{PNG_FILE_EXTENSION}"

    written = create_round_sheet_builder().build(species_folder, round_sheet_renders, output)

    assert [sheet] == written
    assert [sheet] == sorted(output.iterdir())
    assert expected_round_sheet == PngReader().read(sheet)
