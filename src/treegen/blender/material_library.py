import bpy

from treegen.constants import SLOT_PREVIEW_COLOURS


class MaterialLibrary:
    def slot(self, name: str) -> bpy.types.Material:
        existing = bpy.data.materials.get(name)
        if existing is not None:
            return existing
        material = bpy.data.materials.new(name)
        material.diffuse_color = SLOT_PREVIEW_COLOURS[name]
        return material
