from collections.abc import Sequence
from pathlib import Path
from typing import Any

from treegen.constants import DATA_COLOUR_SPACE, PNG_FILE_EXTENSION


class AtlasComposer:
    def __init__(self, bpy: Any, numpy: Any) -> None:
        self._bpy = bpy
        self._numpy = numpy

    def compose(self, view_paths: Sequence[Path], target_path: Path, with_alpha: bool) -> Path:
        atlas = self._numpy.concatenate([self._pixels(path) for path in view_paths], axis=1)
        height, width, _ = atlas.shape
        image = self._bpy.data.images.new(target_path.stem, width, height, alpha=with_alpha)
        image.colorspace_settings.name = DATA_COLOUR_SPACE
        image.pixels.foreach_set(atlas.ravel())
        image.filepath_raw = str(target_path)
        image.file_format = PNG_FILE_EXTENSION.lstrip(".").upper()
        target_path.parent.mkdir(parents=True, exist_ok=True)
        image.save()
        self._bpy.data.images.remove(image)
        return target_path

    def _pixels(self, path: Path) -> Any:
        image = self._bpy.data.images.load(str(path))
        image.colorspace_settings.name = DATA_COLOUR_SPACE
        width, height = image.size
        pixels = self._numpy.empty(width * height * image.channels, dtype=self._numpy.float32)
        image.pixels.foreach_get(pixels)
        channels = image.channels
        self._bpy.data.images.remove(image)
        return pixels.reshape(height, width, channels)


def create_atlas_composer() -> AtlasComposer:
    import bpy
    import numpy

    return AtlasComposer(bpy, numpy)
