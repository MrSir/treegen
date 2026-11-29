from collections.abc import Sequence
from pathlib import Path
from typing import Any

import bpy
import numpy

from treegen.constants import DATA_COLOUR_SPACE, PNG_FILE_EXTENSION


class AtlasComposer:
    def compose(self, view_paths: Sequence[Path], target_path: Path, with_alpha: bool) -> Path:
        atlas = numpy.concatenate([self._pixels(path) for path in view_paths], axis=1)
        height, width, _ = atlas.shape
        image = bpy.data.images.new(target_path.stem, width, height, alpha=with_alpha)
        image.colorspace_settings.name = DATA_COLOUR_SPACE
        image.pixels.foreach_set(atlas.ravel())
        image.filepath_raw = str(target_path)
        image.file_format = PNG_FILE_EXTENSION.lstrip(".").upper()
        target_path.parent.mkdir(parents=True, exist_ok=True)
        image.save()
        bpy.data.images.remove(image)
        return target_path

    @staticmethod
    def _pixels(path: Path) -> Any:
        image = bpy.data.images.load(str(path))
        image.colorspace_settings.name = DATA_COLOUR_SPACE
        width, height = image.size
        pixels = numpy.empty(width * height * image.channels, dtype=numpy.float32)
        image.pixels.foreach_get(pixels)
        channels = image.channels
        bpy.data.images.remove(image)
        return pixels.reshape(height, width, channels)
