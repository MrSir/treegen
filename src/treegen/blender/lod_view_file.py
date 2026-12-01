from collections.abc import Sequence
from pathlib import Path
from typing import Any

from treegen.blender.blend_file import BlendFile, create_blend_file
from treegen.blender.textured_materials import TexturedMaterials, create_textured_materials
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
    def __init__(self, bpy: Any, blend_file: BlendFile, materials: TexturedMaterials) -> None:
        self._bpy = bpy
        self._blend_file = blend_file
        self._materials = materials

    def save(self, folder: SpeciesFolder, lod_objects: Sequence[Any]) -> Path:
        self._spread(lod_objects, LOD_VIEW_SPACING)
        try:
            self._texture_slot(folder, BARK_SLOT, True, False)
            self._texture_slot(folder, CARDS_SLOT, False, True)
            for name in (SKELETON_COLLECTION, BILLBOARD_COLLECTION):
                self._hide(self._bpy.data.collections.get(name))
            self._relative_images(folder)
            self._blend_file.save(folder.lods_blend_path)
        finally:
            self._spread(lod_objects, 0.0)
        return folder.lods_blend_path

    def _spread(self, lod_objects: Sequence[Any], spacing: float) -> None:
        for index, lod_object in enumerate(lod_objects):
            lod_object.location.x = index * spacing
        self._bpy.context.view_layer.update()

    def _texture_slot(self, folder: SpeciesFolder, slot: str, has_roughness: bool, alpha: bool) -> None:
        material = self._bpy.data.materials.get(slot)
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

    def _relative_images(self, folder: SpeciesFolder) -> None:
        for image in self._bpy.data.images:
            if image.filepath and not image.filepath.startswith(BLEND_RELATIVE_PREFIX):
                image.filepath = self._bpy.path.relpath(image.filepath, start=str(folder.root))

    @staticmethod
    def _hide(collection: Any) -> None:
        if collection is None:
            return
        collection.hide_viewport = True
        collection.hide_render = True


def create_lod_view_file() -> LodViewFile:
    import bpy

    return LodViewFile(bpy, create_blend_file(), create_textured_materials())
