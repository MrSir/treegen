import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import pytest_mock

from tests.constants import ADAPTER_RELATIVE_IMAGE, ADAPTER_TEXTURE_PATH
from treegen.blender.lod_view_file import LodViewFile, create_lod_view_file
from treegen.constants import (
    BARK_SLOT,
    BILLBOARD_COLLECTION,
    CARDS_SLOT,
    COLOUR_MAP_SUFFIX,
    LOD_VIEW_SPACING,
    NORMAL_MAP_SUFFIX,
    ROUGHNESS_MAP_SUFFIX,
    SKELETON_COLLECTION,
)
from treegen.services.species.species_folder import SpeciesFolder

LOD_VIEW_FILE = "treegen.blender.lod_view_file"


@pytest.fixture
def blend_file(mocker: pytest_mock.MockerFixture) -> MagicMock:
    return mocker.MagicMock()


@pytest.fixture
def materials(mocker: pytest_mock.MockerFixture) -> MagicMock:
    return mocker.MagicMock()


@pytest.fixture
def view_file(bpy: MagicMock, blend_file: MagicMock, materials: MagicMock) -> LodViewFile:
    return LodViewFile(bpy, blend_file, materials)


@pytest.fixture
def colour_map(species_folder: SpeciesFolder) -> Path:
    path = species_folder.source_texture_path(BARK_SLOT, COLOUR_MAP_SUFFIX)
    path.parent.mkdir(parents=True)
    path.write_bytes(b"")
    return path


def test_save(
    view_file: LodViewFile,
    bpy: MagicMock,
    blend_file: MagicMock,
    species_folder: SpeciesFolder,
    mocker: pytest_mock.MockerFixture,
) -> None:
    spread = mocker.patch(f"{LOD_VIEW_FILE}.LodViewFile._spread")
    texture_slot = mocker.patch(f"{LOD_VIEW_FILE}.LodViewFile._texture_slot")
    hide = mocker.patch(f"{LOD_VIEW_FILE}.LodViewFile._hide")
    relative_images = mocker.patch(f"{LOD_VIEW_FILE}.LodViewFile._relative_images")
    lod_objects = [mocker.MagicMock(), mocker.MagicMock()]

    assert species_folder.lods_blend_path == view_file.save(species_folder, lod_objects)

    assert [mocker.call(lod_objects, LOD_VIEW_SPACING), mocker.call(lod_objects, 0.0)] == spread.call_args_list
    assert [
        mocker.call(species_folder, BARK_SLOT, True, False),
        mocker.call(species_folder, CARDS_SLOT, False, True),
    ] == texture_slot.call_args_list
    assert [mocker.call(SKELETON_COLLECTION), mocker.call(BILLBOARD_COLLECTION)] == (
        bpy.data.collections.get.call_args_list
    )
    assert [mocker.call(bpy.data.collections.get.return_value)] * 2 == hide.call_args_list
    relative_images.assert_called_once_with(species_folder)
    blend_file.save.assert_called_once_with(species_folder.lods_blend_path)


def recorded_positions(bpy: MagicMock, lod_objects: list[MagicMock]) -> list[list[float]]:
    positions: list[list[float]] = []

    def record() -> None:
        positions.append([lod_object.location.x for lod_object in lod_objects])

    bpy.context.view_layer.update.side_effect = record
    return positions


def test_save_moves_the_lods_back_after_a_failed_save(
    view_file: LodViewFile,
    bpy: MagicMock,
    blend_file: MagicMock,
    species_folder: SpeciesFolder,
    mocker: pytest_mock.MockerFixture,
) -> None:
    blend_file.save.side_effect = OSError("disk full")
    lod_objects = [mocker.MagicMock(), mocker.MagicMock(), mocker.MagicMock()]
    positions = recorded_positions(bpy, lod_objects)

    with pytest.raises(OSError, match="disk full"):
        view_file.save(species_folder, lod_objects)

    assert [[0.0, LOD_VIEW_SPACING, 2 * LOD_VIEW_SPACING], [0.0, 0.0, 0.0]] == positions
    assert [0.0, 0.0, 0.0] == [lod_object.location.x for lod_object in lod_objects]
    blend_file.save.assert_called_once_with(species_folder.lods_blend_path)


def test_save_moves_the_lods_back_after_a_failed_texture(
    view_file: LodViewFile,
    bpy: MagicMock,
    blend_file: MagicMock,
    materials: MagicMock,
    species_folder: SpeciesFolder,
    colour_map: Path,
    mocker: pytest_mock.MockerFixture,
) -> None:
    materials.apply.side_effect = RuntimeError("texture failed")
    lod_objects = [mocker.MagicMock(), mocker.MagicMock(), mocker.MagicMock()]
    positions = recorded_positions(bpy, lod_objects)

    with pytest.raises(RuntimeError, match="texture failed"):
        view_file.save(species_folder, lod_objects)

    assert [[0.0, LOD_VIEW_SPACING, 2 * LOD_VIEW_SPACING], [0.0, 0.0, 0.0]] == positions
    assert [0.0, 0.0, 0.0] == [lod_object.location.x for lod_object in lod_objects]
    assert colour_map == materials.apply.call_args.args[1]
    blend_file.save.assert_not_called()


def test_spread(view_file: LodViewFile, bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    lod_objects = [mocker.MagicMock(), mocker.MagicMock(), mocker.MagicMock()]

    view_file._spread(lod_objects, LOD_VIEW_SPACING)

    assert [0.0, LOD_VIEW_SPACING, 2 * LOD_VIEW_SPACING] == [lod_object.location.x for lod_object in lod_objects]
    bpy.context.view_layer.update.assert_called_once()


@pytest.mark.parametrize(
    ("has_roughness", "alpha", "checked_suffixes", "expected_roughness"),
    [
        (True, False, (NORMAL_MAP_SUFFIX, ROUGHNESS_MAP_SUFFIX), "roughness"),
        (False, True, (NORMAL_MAP_SUFFIX,), None),
    ],
)
def test_texture_slot(
    has_roughness: bool,
    alpha: bool,
    checked_suffixes: tuple[str, ...],
    expected_roughness: str | None,
    view_file: LodViewFile,
    bpy: MagicMock,
    materials: MagicMock,
    species_folder: SpeciesFolder,
    colour_map: Path,
    mocker: pytest_mock.MockerFixture,
) -> None:
    existing = mocker.patch(f"{LOD_VIEW_FILE}.LodViewFile._existing", side_effect=["normal", "roughness"])

    view_file._texture_slot(species_folder, BARK_SLOT, has_roughness, alpha)

    bpy.data.materials.get.assert_called_once_with(BARK_SLOT)
    assert [mocker.call(species_folder.source_texture_path(BARK_SLOT, suffix)) for suffix in checked_suffixes] == (
        existing.call_args_list
    )
    materials.apply.assert_called_once_with(
        bpy.data.materials.get.return_value,
        colour_map,
        "normal",
        expected_roughness,
        alpha,
    )


def test_texture_slot_skips_a_missing_material(
    view_file: LodViewFile,
    bpy: MagicMock,
    materials: MagicMock,
    species_folder: SpeciesFolder,
    colour_map: Path,
) -> None:
    bpy.data.materials.get.return_value = None

    view_file._texture_slot(species_folder, BARK_SLOT, True, False)

    assert colour_map.is_file() is True
    materials.apply.assert_not_called()


def test_texture_slot_skips_a_missing_colour_map(
    view_file: LodViewFile,
    materials: MagicMock,
    species_folder: SpeciesFolder,
) -> None:
    view_file._texture_slot(species_folder, BARK_SLOT, True, False)

    materials.apply.assert_not_called()


def test_existing_returns_a_file(tmp_path: Path) -> None:
    path = tmp_path / ADAPTER_TEXTURE_PATH
    path.write_bytes(b"")

    assert path == LodViewFile._existing(path)


def test_existing_skips_a_missing_file(tmp_path: Path) -> None:
    assert LodViewFile._existing(tmp_path / ADAPTER_TEXTURE_PATH) is None


def test_relative_images(
    view_file: LodViewFile,
    bpy: MagicMock,
    species_folder: SpeciesFolder,
    mocker: pytest_mock.MockerFixture,
) -> None:
    absolute = mocker.MagicMock(filepath=str(species_folder.root / ADAPTER_TEXTURE_PATH))
    relative = mocker.MagicMock(filepath=ADAPTER_RELATIVE_IMAGE)
    unsaved = mocker.MagicMock(filepath="")
    bpy.data.images = [absolute, relative, unsaved]
    absolute_path = absolute.filepath

    view_file._relative_images(species_folder)

    bpy.path.relpath.assert_called_once_with(absolute_path, start=str(species_folder.root))
    assert [bpy.path.relpath.return_value, ADAPTER_RELATIVE_IMAGE, ""] == [image.filepath for image in bpy.data.images]


def test_hide(mocker: pytest_mock.MockerFixture) -> None:
    collection = mocker.MagicMock()

    LodViewFile._hide(collection)

    assert (True, True) == (collection.hide_viewport, collection.hide_render)


def test_hide_ignores_a_missing_collection() -> None:
    assert LodViewFile._hide(None) is None


def test_create_lod_view_file(bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    modules = mocker.patch.dict(sys.modules, {"bpy": bpy})
    create_blend_file = mocker.patch(f"{LOD_VIEW_FILE}.create_blend_file")
    create_materials = mocker.patch(f"{LOD_VIEW_FILE}.create_textured_materials")
    view_file_class = mocker.patch(f"{LOD_VIEW_FILE}.LodViewFile")

    assert view_file_class.return_value == create_lod_view_file()

    view_file_class.assert_called_once_with(
        modules["bpy"],
        create_blend_file.return_value,
        create_materials.return_value,
    )
