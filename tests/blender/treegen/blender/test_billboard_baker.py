import struct
from pathlib import Path

from tests.blender.tree_builds import BuiltTree
from tests.constants import (
    BLENDER_PNG_COLOUR_TYPE_OFFSET,
    BLENDER_PNG_COLOUR_TYPE_RGB,
    BLENDER_PNG_COLOUR_TYPE_RGBA,
    BLENDER_PNG_HEADER_LENGTH,
    BLENDER_PNG_SIZE_FORMAT,
    BLENDER_PNG_SIZE_SLICE,
)
from treegen.constants import BILLBOARD_TEXTURE_SIZE, COLOUR_MAP_SUFFIX, NORMAL_MAP_SUFFIX, PNG_SIGNATURE


def png_header(path: Path) -> tuple[bytes, int, int, int]:
    header = path.read_bytes()[:BLENDER_PNG_HEADER_LENGTH]
    width, height = struct.unpack(BLENDER_PNG_SIZE_FORMAT, header[BLENDER_PNG_SIZE_SLICE])
    return header[: len(PNG_SIGNATURE)], width, height, header[BLENDER_PNG_COLOUR_TYPE_OFFSET]


def test_bake_writes_square_colour_and_normal_maps(built_example: BuiltTree) -> None:
    folder = built_example.folder

    assert [
        (PNG_SIGNATURE, BILLBOARD_TEXTURE_SIZE, BILLBOARD_TEXTURE_SIZE, BLENDER_PNG_COLOUR_TYPE_RGBA),
        (PNG_SIGNATURE, BILLBOARD_TEXTURE_SIZE, BILLBOARD_TEXTURE_SIZE, BLENDER_PNG_COLOUR_TYPE_RGB),
    ] == [png_header(folder.billboard_texture_path(suffix)) for suffix in (COLOUR_MAP_SUFFIX, NORMAL_MAP_SUFFIX)]
