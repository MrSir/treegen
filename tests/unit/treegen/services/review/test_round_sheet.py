from pathlib import Path

import pytest_mock

from tests.constants import SPECIES_FOLDER_NAME
from treegen.services.review.round_sheet import RoundSheetBuilder, create_round_sheet_builder
from treegen.services.species.species_folder import SpeciesFolder

ROUND_SHEET = "treegen.services.review.round_sheet"


def test_build(tmp_path: Path, mocker: pytest_mock.MockerFixture) -> None:
    folder = SpeciesFolder(tmp_path / SPECIES_FOLDER_NAME)
    folder.reference_folder.mkdir(parents=True)
    folder.reference_render_path("side").write_bytes(b"")
    folder.reference_render_path("front").write_bytes(b"")
    renders = tmp_path / "renders"
    renders.mkdir()
    for name in ("side.png", "front.png", "top.png", "notes.txt"):
        (renders / name).write_bytes(b"")
    output = tmp_path / "out" / "sheets"
    reader = mocker.MagicMock()
    reader.read.side_effect = ["front_reference", "front_render", "side_reference", "side_render"]
    composer = mocker.MagicMock()
    front_sheet = mocker.MagicMock(width=10, height=4, channels=3, rows=("a",))
    side_sheet = mocker.MagicMock(width=12, height=5, channels=4, rows=("b",))
    composer.compose.side_effect = [front_sheet, side_sheet]
    writer = mocker.MagicMock()

    written = RoundSheetBuilder(reader, composer, writer).build(folder, renders, output)

    assert [output / "front.png", output / "side.png"] == written
    assert output.is_dir() is True
    assert [
        mocker.call(folder.reference_render_path("front")),
        mocker.call(renders / "front.png"),
        mocker.call(folder.reference_render_path("side")),
        mocker.call(renders / "side.png"),
    ] == reader.read.call_args_list
    assert [
        mocker.call("front_reference", "front_render"),
        mocker.call("side_reference", "side_render"),
    ] == composer.compose.call_args_list
    assert [
        mocker.call(output / "front.png", 10, 4, 3, ("a",)),
        mocker.call(output / "side.png", 12, 5, 4, ("b",)),
    ] == writer.write.call_args_list


def test_create_round_sheet_builder(mocker: pytest_mock.MockerFixture) -> None:
    reader_class = mocker.patch(f"{ROUND_SHEET}.PngReader")
    composer_class = mocker.patch(f"{ROUND_SHEET}.SideBySideComposer")
    writer_class = mocker.patch(f"{ROUND_SHEET}.PngWriter")
    builder_class = mocker.patch(f"{ROUND_SHEET}.RoundSheetBuilder")
    assert builder_class.return_value == create_round_sheet_builder()
    builder_class.assert_called_once_with(
        reader_class.return_value,
        composer_class.return_value,
        writer_class.return_value,
    )
    reader_class.assert_called_once()
    composer_class.assert_called_once()
    writer_class.assert_called_once()
