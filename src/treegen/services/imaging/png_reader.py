import os
import struct
import zlib
from dataclasses import dataclass

from treegen.constants import (
    PNG_BIT_DEPTH,
    PNG_COLOUR_TYPES,
    PNG_FILTER_AVERAGE,
    PNG_FILTER_PAETH,
    PNG_FILTER_SUB,
    PNG_FILTER_UP,
    PNG_SIGNATURE,
)


class PngReadError(ValueError):
    pass


@dataclass(frozen=True)
class PngImage:
    width: int
    height: int
    channels: int
    rows: tuple[bytes, ...]


class PngReader:
    def read(self, path: str | os.PathLike[str]) -> PngImage:
        with open(path, "rb") as png_file:
            return self.decode(png_file.read())

    def decode(self, data: bytes) -> PngImage:
        if not data.startswith(PNG_SIGNATURE):
            raise PngReadError("not a PNG file")
        chunks = self._chunks(data)
        width, height, channels = self._header(chunks)
        raw = zlib.decompress(b"".join(body for tag, body in chunks if tag == b"IDAT"))
        return PngImage(width, height, channels, self._unfilter(raw, width * channels, height, channels))

    @staticmethod
    def _chunks(data: bytes) -> list[tuple[bytes, bytes]]:
        chunks: list[tuple[bytes, bytes]] = []
        offset = len(PNG_SIGNATURE)
        while offset + 8 <= len(data):
            length, tag = struct.unpack(">I4s", data[offset : offset + 8])
            if tag == b"IEND":
                return chunks
            chunks.append((tag, data[offset + 8 : offset + 8 + length]))
            offset += 12 + length
        raise PngReadError("missing IEND chunk")

    @staticmethod
    def _header(chunks: list[tuple[bytes, bytes]]) -> tuple[int, int, int]:
        if not chunks or chunks[0][0] != b"IHDR":
            raise PngReadError("missing IHDR chunk")
        width, height, depth, colour_type, _, _, interlace = struct.unpack(">IIBBBBB", chunks[0][1])
        channels = next((count for count, kind in PNG_COLOUR_TYPES.items() if kind == colour_type), None)
        if depth != PNG_BIT_DEPTH or channels is None or interlace:
            raise PngReadError(f"unsupported PNG: bit depth {depth}, colour type {colour_type}, interlace {interlace}")
        return width, height, channels

    def _unfilter(self, raw: bytes, stride: int, height: int, channels: int) -> tuple[bytes, ...]:
        rows: list[bytes] = []
        previous = bytearray(stride)
        for row_index in range(height):
            start = row_index * (stride + 1)
            row = bytearray(raw[start + 1 : start + 1 + stride])
            self._reconstruct(raw[start], row, previous, channels)
            rows.append(bytes(row))
            previous = row
        return tuple(rows)

    @staticmethod
    def _reconstruct(kind: int, row: bytearray, previous: bytearray, channels: int) -> None:
        if kind == PNG_FILTER_SUB:
            for index in range(channels, len(row)):
                row[index] = (row[index] + row[index - channels]) & 0xFF
            return
        if kind == PNG_FILTER_UP:
            for index in range(len(row)):
                row[index] = (row[index] + previous[index]) & 0xFF
            return
        if kind == PNG_FILTER_AVERAGE:
            for index in range(len(row)):
                left = row[index - channels] if index >= channels else 0
                row[index] = (row[index] + ((left + previous[index]) >> 1)) & 0xFF
            return
        if kind == PNG_FILTER_PAETH:
            for index in range(len(row)):
                left = row[index - channels] if index >= channels else 0
                above = previous[index]
                corner = previous[index - channels] if index >= channels else 0
                row[index] = (row[index] + PngReader._paeth(left, above, corner)) & 0xFF
            return
        if kind:
            raise PngReadError(f"unknown PNG filter {kind}")

    @staticmethod
    def _paeth(left: int, above: int, corner: int) -> int:
        estimate = left + above - corner
        to_left = abs(estimate - left)
        to_above = abs(estimate - above)
        to_corner = abs(estimate - corner)
        if to_left <= to_above and to_left <= to_corner:
            return left
        if to_above <= to_corner:
            return above
        return corner
