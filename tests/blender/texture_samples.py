from pathlib import Path
from typing import Any

from tests.constants import BLENDER_SAMPLE_TEXTURE_SIZE, BLENDER_SAMPLE_TEXTURE_VALUE
from treegen.services.imaging.png_writer import PngWriter


def write_texture(path: Path, channels: int) -> None:
    row = bytes([BLENDER_SAMPLE_TEXTURE_VALUE] * BLENDER_SAMPLE_TEXTURE_SIZE * channels)
    PngWriter().write(
        path,
        BLENDER_SAMPLE_TEXTURE_SIZE,
        BLENDER_SAMPLE_TEXTURE_SIZE,
        channels,
        [row] * BLENDER_SAMPLE_TEXTURE_SIZE,
    )


def links_of(material: Any) -> frozenset[tuple[str, str, str, str]]:
    return frozenset(
        (link.from_node.bl_idname, link.from_socket.name, link.to_node.bl_idname, link.to_socket.name)
        for link in material.node_tree.links
    )
