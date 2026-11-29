import os
import struct
import zlib
from collections.abc import Sequence

from treegen.constants import (
    PNG_BIT_DEPTH,
    PNG_COLOUR_TYPES,
    PNG_COMPRESSION_LEVEL,
    PNG_FILTER_NONE,
    PNG_SIGNATURE,
)


class PngWriter:
    def encode(self, width: int, height: int, channels: int, rows: Sequence[bytes | bytearray]) -> bytes:
        if channels not in PNG_COLOUR_TYPES:
            raise ValueError(f"PNG channel count {channels} is not one of {tuple(PNG_COLOUR_TYPES)}")
        if len(rows) != height or any(len(row) != width * channels for row in rows):
            raise ValueError(f"PNG rows do not match {width} x {height} x {channels}")
        header = struct.pack(">IIBBBBB", width, height, PNG_BIT_DEPTH, PNG_COLOUR_TYPES[channels], 0, 0, 0)
        data = zlib.compress(b"".join(PNG_FILTER_NONE + bytes(row) for row in rows), PNG_COMPRESSION_LEVEL)
        return PNG_SIGNATURE + self._chunk(b"IHDR", header) + self._chunk(b"IDAT", data) + self._chunk(b"IEND", b"")

    def write(
        self,
        path: str | os.PathLike[str],
        width: int,
        height: int,
        channels: int,
        rows: Sequence[bytes | bytearray],
    ) -> None:
        with open(path, "wb") as png_file:
            png_file.write(self.encode(width, height, channels, rows))

    @staticmethod
    def _chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
