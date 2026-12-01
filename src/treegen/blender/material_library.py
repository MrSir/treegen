from typing import Any

from treegen.constants import SLOT_PREVIEW_COLOURS


class MaterialLibrary:
    def __init__(self, bpy: Any) -> None:
        self._bpy = bpy

    def slot(self, name: str) -> Any:
        existing = self._bpy.data.materials.get(name)
        if existing is not None:
            return existing
        material = self._bpy.data.materials.new(name)
        material.diffuse_color = SLOT_PREVIEW_COLOURS[name]
        return material


def create_material_library() -> MaterialLibrary:
    import bpy

    return MaterialLibrary(bpy)
