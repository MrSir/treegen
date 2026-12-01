from unittest.mock import MagicMock

import pytest
import pytest_mock

from tests.constants import ADAPTER_COLOUR_SPACE, ADAPTER_RENDER_METHOD
from treegen.blender.lod_view_file import create_lod_view_file
from treegen.constants import (
    BARK_SLOT,
    CARDS_SLOT,
    COLOUR_MAP_SUFFIX,
    DATA_COLOUR_SPACE,
    NORMAL_MAP_SUFFIX,
    ROUGHNESS_MAP_SUFFIX,
    VIEW_ALPHA_CLIP_RENDER_METHOD,
)
from treegen.services.species.species_folder import SpeciesFolder

ALL_MAPS = (
    (BARK_SLOT, COLOUR_MAP_SUFFIX),
    (BARK_SLOT, NORMAL_MAP_SUFFIX),
    (BARK_SLOT, ROUGHNESS_MAP_SUFFIX),
    (CARDS_SLOT, COLOUR_MAP_SUFFIX),
    (CARDS_SLOT, NORMAL_MAP_SUFFIX),
    (CARDS_SLOT, ROUGHNESS_MAP_SUFFIX),
)


@pytest.fixture
def slot_materials(bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> dict[str, MagicMock]:
    materials = {BARK_SLOT: mocker.MagicMock(), CARDS_SLOT: mocker.MagicMock()}
    for material in materials.values():
        material.surface_render_method = ADAPTER_RENDER_METHOD
    bpy.data.materials.get.side_effect = materials.get
    return materials


@pytest.fixture
def loaded_images(bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> dict[str, MagicMock]:
    images: dict[str, MagicMock] = {}

    def load(path: str, check_existing: bool) -> MagicMock:
        image = mocker.MagicMock(filepath=path, check_existing=check_existing)
        image.colorspace_settings.name = ADAPTER_COLOUR_SPACE
        images[path] = image
        return image

    bpy.data.images.load.side_effect = load
    return images


def write_maps(folder: SpeciesFolder, maps: tuple[tuple[str, str], ...]) -> None:
    folder.textures_folder.mkdir()
    for slot, suffix in maps:
        folder.source_texture_path(slot, suffix).write_bytes(b"")


def node_types(material: MagicMock) -> list[str]:
    return [call.args[0] for call in material.node_tree.nodes.new.call_args_list]


@pytest.mark.usefixtures("blender_modules", "slot_materials")
def test_save_loads_every_existing_map_except_cards_roughness(
    loaded_images: dict[str, MagicMock],
    species_folder: SpeciesFolder,
) -> None:
    write_maps(species_folder, ALL_MAPS)

    create_lod_view_file().save(species_folder, [])

    assert {
        str(species_folder.source_texture_path(slot, suffix)): suffix != COLOUR_MAP_SUFFIX
        for slot, suffix in ALL_MAPS[:-1]
    } == {path: image.colorspace_settings.name == DATA_COLOUR_SPACE for path, image in loaded_images.items()}


@pytest.mark.usefixtures("blender_modules", "loaded_images")
def test_save_alpha_clips_only_the_cards(slot_materials: dict[str, MagicMock], species_folder: SpeciesFolder) -> None:
    write_maps(species_folder, ALL_MAPS)

    create_lod_view_file().save(species_folder, [])

    assert (ADAPTER_RENDER_METHOD, VIEW_ALPHA_CLIP_RENDER_METHOD) == (
        slot_materials[BARK_SLOT].surface_render_method,
        slot_materials[CARDS_SLOT].surface_render_method,
    )


@pytest.mark.usefixtures("blender_modules", "loaded_images")
def test_save_builds_a_normal_map_only_where_one_exists(
    slot_materials: dict[str, MagicMock],
    species_folder: SpeciesFolder,
) -> None:
    write_maps(
        species_folder,
        ((BARK_SLOT, COLOUR_MAP_SUFFIX), (CARDS_SLOT, COLOUR_MAP_SUFFIX), (CARDS_SLOT, NORMAL_MAP_SUFFIX)),
    )

    create_lod_view_file().save(species_folder, [])

    assert ["ShaderNodeBsdfPrincipled", "ShaderNodeOutputMaterial", "ShaderNodeTexImage"] == node_types(
        slot_materials[BARK_SLOT]
    )
    assert "ShaderNodeNormalMap" in node_types(slot_materials[CARDS_SLOT])


@pytest.mark.usefixtures("blender_modules")
def test_save_keeps_the_preview_materials_without_colour_maps(
    bpy: MagicMock,
    slot_materials: dict[str, MagicMock],
    loaded_images: dict[str, MagicMock],
    species_folder: SpeciesFolder,
) -> None:
    write_maps(species_folder, ((BARK_SLOT, NORMAL_MAP_SUFFIX),))

    assert species_folder.lods_blend_path == create_lod_view_file().save(species_folder, [])

    assert {} == loaded_images
    assert [[], []] == [node_types(material) for material in slot_materials.values()]
    bpy.ops.wm.save_as_mainfile.assert_called_once_with(
        filepath=str(species_folder.lods_blend_path),
        check_existing=False,
    )
