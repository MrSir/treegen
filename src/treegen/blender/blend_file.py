from pathlib import Path

import bpy


class BlendFile:
    def reset(self) -> None:
        bpy.ops.wm.read_factory_settings(use_empty=True)

    def open(self, path: Path) -> None:
        bpy.ops.wm.open_mainfile(filepath=str(path))

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(path), check_existing=False)
