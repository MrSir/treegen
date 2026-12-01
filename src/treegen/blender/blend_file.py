from pathlib import Path
from typing import Any


class BlendFile:
    def __init__(self, bpy: Any) -> None:
        self._bpy = bpy

    def reset(self) -> None:
        self._bpy.ops.wm.read_factory_settings(use_empty=True)

    def open(self, path: Path) -> None:
        self._bpy.ops.wm.open_mainfile(filepath=str(path))

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._bpy.context.preferences.filepaths.save_version = 0
        self._bpy.ops.wm.save_as_mainfile(filepath=str(path), check_existing=False)


def create_blend_file() -> BlendFile:
    import bpy

    return BlendFile(bpy)
