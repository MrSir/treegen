from collections.abc import Sequence
from pathlib import Path

import bpy

from treegen.blender.blend_file import BlendFile
from treegen.blender.textured_materials import TexturedMaterials
from treegen.constants import (
    BARK_SLOT,
    BILLBOARD_COLLECTION,
    BLEND_RELATIVE_PREFIX,
    CARDS_SLOT,
    COLOUR_MAP_SUFFIX,
    LOD_VIEW_SPACING,
    NORMAL_MAP_SUFFIX,
    ROUGHNESS_MAP_SUFFIX,
    SKELETON_COLLECTION,
)
from treegen.services.species.species_folder import SpeciesFolder


class LodViewFile:
    def __init__(self, blend_file: BlendFile, materials: TexturedMaterials) -> None:
        self._blend_file = blend_file
        self._materials = materials

    def save(self, folder: SpeciesFolder, lod_objects: Sequence[bpy.types.Object]) -> Path:
        self._spread(lod_objects, LOD_VIEW_SPACING)
        self._texture_slot(folder, BARK_SLOT, True, False)
        self._texture_slot(folder, CARDS_SLOT, False, True)
        for name in (SKELETON_COLLECTION, BILLBOARD_COLLECTION):
            self._hide(bpy.data.collections.get(name))
        self._relative_images(folder)
        self._blend_file.save(folder.lods_blend_path)
        self._spread(lod_objects, 0.0)
        return folder.lods_blend_path

    @staticmethod
    def _spread(lod_objects: Sequence[bpy.types.Object], spacing: float) -> None:
        for index, lod_object in enumerate(lod_objects):
            lod_object.location.x = index * spacing
        bpy.context.view_layer.update()

    def _texture_slot(self, folder: SpeciesFolder, slot: str, has_roughness: bool, alpha: bool) -> None:
        material = bpy.data.materials.get(slot)
        colour = folder.source_texture_path(slot, COLOUR_MAP_SUFFIX)
        if material is None or not colour.is_file():
            return
        self._materials.apply(
            material,
            colour,
            self._existing(folder.source_texture_path(slot, NORMAL_MAP_SUFFIX)),
            self._existing(folder.source_texture_path(slot, ROUGHNESS_MAP_SUFFIX)) if has_roughness else None,
            alpha,
        )

    @staticmethod
    def _existing(path: Path) -> Path | None:
        return path if path.is_file() else None

    @staticmethod
    def _relative_images(folder: SpeciesFolder) -> None:
        for image in bpy.data.images:
            if image.filepath and not image.filepath.startswith(BLEND_RELATIVE_PREFIX):
                image.filepath = bpy.path.relpath(image.filepath, start=str(folder.root))

    @staticmethod
    def _hide(collection: bpy.types.Collection | None) -> None:
        if collection is None:
            return
        collection.hide_viewport = True
        collection.hide_render = True
