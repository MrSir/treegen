from dataclasses import dataclass

import bpy
import pytest

from tests.blender.texture_samples import links_of, write_texture
from tests.blender.tree_builds import TreeBuilds
from tests.constants import (
    BLENDER_ALPHA_LINK,
    BLENDER_REFERENCE_SEED,
    BLENDER_TEXTURE_CHANNELS,
    BLENDER_TEXTURED_SPECIES,
    BLENDER_TREES_FOLDER,
)
from treegen.blender.blend_file import create_blend_file
from treegen.constants import (
    BARK_SLOT,
    BLEND_RELATIVE_PREFIX,
    CARDS_SLOT,
    COLOUR_MAP_SUFFIX,
    DATA_COLOUR_SPACE,
    VIEW_ALPHA_CLIP_RENDER_METHOD,
)
from treegen.services.species.species_folder import SpeciesFolder


@dataclass(frozen=True)
class SlotMaterial:
    images: tuple[tuple[str, bool], ...]
    alpha_clipped: bool
    backface_culling: bool


def slot_material(slot: str) -> SlotMaterial:
    material = bpy.data.materials[slot]
    images = [node.image for node in material.node_tree.nodes if node.bl_idname == "ShaderNodeTexImage"]
    return SlotMaterial(
        images=tuple(
            sorted(
                (image.filepath.replace("\\", "/"), image.colorspace_settings.name == DATA_COLOUR_SPACE)
                for image in images
            ),
        ),
        alpha_clipped=BLENDER_ALPHA_LINK in links_of(material)
        and VIEW_ALPHA_CLIP_RENDER_METHOD == material.surface_render_method,
        backface_culling=material.use_backface_culling,
    )


def expected_images(folder: SpeciesFolder, slot: str) -> tuple[tuple[str, bool], ...]:
    return tuple(
        sorted(
            (
                BLEND_RELATIVE_PREFIX + folder.source_texture_path(slot, suffix).relative_to(folder.root).as_posix(),
                suffix != COLOUR_MAP_SUFFIX,
            )
            for texture_slot, suffix in BLENDER_TEXTURE_CHANNELS
            if texture_slot == slot
        ),
    )


@pytest.fixture(scope="module")
def textured_folder(tmp_path_factory: pytest.TempPathFactory, tree_builds: TreeBuilds) -> SpeciesFolder:
    folder = SpeciesFolder(
        tree_builds.species_folder(tmp_path_factory.mktemp(BLENDER_TREES_FOLDER), BLENDER_TEXTURED_SPECIES),
    )
    folder.textures_folder.mkdir()
    for (slot, suffix), channels in BLENDER_TEXTURE_CHANNELS.items():
        write_texture(folder.source_texture_path(slot, suffix), channels)
    tree_builds.build(folder.root, BLENDER_REFERENCE_SEED)
    create_blend_file().open(folder.lods_blend_path)
    return folder


def test_save_textures_the_bark_and_cards_slots(textured_folder: SpeciesFolder) -> None:
    assert {
        BARK_SLOT: SlotMaterial(expected_images(textured_folder, BARK_SLOT), False, False),
        CARDS_SLOT: SlotMaterial(expected_images(textured_folder, CARDS_SLOT), True, False),
    } == {slot: slot_material(slot) for slot in (BARK_SLOT, CARDS_SLOT)}
