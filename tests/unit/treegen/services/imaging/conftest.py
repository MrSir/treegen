import struct
import zlib

import pytest

from tests.constants import IMAGING_BIT_DEPTH, IMAGING_PNG_IHDR_FORMAT
from treegen.constants import PNG_SIGNATURE


class PngBytesBuilder:
    def chunk(self, tag: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)

    def header(self, width: int, height: int, colour_type: int, depth: int, interlace: int) -> bytes:
        return self.chunk(
            b"IHDR",
            struct.pack(IMAGING_PNG_IHDR_FORMAT, width, height, depth, colour_type, 0, 0, interlace),
        )

    def build(
        self,
        width: int,
        height: int,
        colour_type: int,
        filtered: bytes,
        depth: int = IMAGING_BIT_DEPTH,
        interlace: int = 0,
        level: int = 6,
    ) -> bytes:
        return (
            PNG_SIGNATURE
            + self.header(width, height, colour_type, depth, interlace)
            + self.chunk(b"IDAT", zlib.compress(filtered, level))
            + self.chunk(b"IEND", b"")
        )


@pytest.fixture
def png_bytes_builder() -> PngBytesBuilder:
    return PngBytesBuilder()
