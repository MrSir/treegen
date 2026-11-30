import pathlib
import zlib

import pytest
import pytest_mock

from tests.constants import (
    IMAGING_GREY_COLOUR_TYPE,
    IMAGING_PNG_FIRST_ROW,
    IMAGING_PNG_SECOND_ROW,
)
from tests.unit.treegen.services.imaging.conftest import PngBytesBuilder
from treegen.constants import PNG_SIGNATURE
from treegen.services.imaging.png_reader import PngImage, PngReader, PngReadError


def test_png_reader_read(tmp_path: pathlib.Path, mocker: pytest_mock.MockerFixture) -> None:
    image = PngImage(1, 1, 1, (bytes(1),))
    decode = mocker.patch("treegen.services.imaging.png_reader.PngReader.decode", return_value=image)
    path = tmp_path / "in.png"
    path.write_bytes(b"png data")

    actual = PngReader().read(path)

    assert image == actual
    decode.assert_called_once_with(b"png data")


@pytest.mark.parametrize(
    ("filter_type", "second_row"),
    [
        (0, bytes([30, 30, 100])),
        (1, bytes([30, 0, 70])),
        (2, bytes([20, 15, 100])),
        (3, bytes([25, 8, 85])),
        (4, bytes([20, 0, 85])),
    ],
)
def test_png_reader_decode_reconstructs_filters(
    filter_type: int,
    second_row: bytes,
    png_bytes_builder: PngBytesBuilder,
) -> None:
    filtered = b"\x00" + IMAGING_PNG_FIRST_ROW + bytes([filter_type]) + second_row
    data = png_bytes_builder.build(3, 2, IMAGING_GREY_COLOUR_TYPE, filtered)

    actual = PngReader().decode(data)

    assert PngImage(3, 2, 1, (IMAGING_PNG_FIRST_ROW, IMAGING_PNG_SECOND_ROW)) == actual


@pytest.mark.parametrize(
    ("filter_type", "second_row", "expected"),
    [
        (1, bytes([200, 100, 0]), bytes([200, 44, 44])),
        (2, bytes([250, 250, 0]), bytes([4, 9, 0])),
        (3, bytes([250, 250, 250]), bytes([255, 129, 58])),
        (4, bytes([250, 250, 0]), bytes([4, 4, 0])),
    ],
)
def test_png_reader_decode_wraps_reconstructed_bytes(
    filter_type: int,
    second_row: bytes,
    expected: bytes,
    png_bytes_builder: PngBytesBuilder,
) -> None:
    filtered = b"\x00" + IMAGING_PNG_FIRST_ROW + bytes([filter_type]) + second_row
    data = png_bytes_builder.build(3, 2, IMAGING_GREY_COLOUR_TYPE, filtered)

    assert expected == PngReader().decode(data).rows[1]


def test_png_reader_decode_reconstructs_multichannel_sub_filter(png_bytes_builder: PngBytesBuilder) -> None:
    filtered = bytes([1, 10, 20, 30, 5, 5, 5])
    data = png_bytes_builder.build(2, 1, 2, filtered)

    assert PngImage(2, 1, 3, (bytes([10, 20, 30, 15, 25, 35]),)) == PngReader().decode(data)


@pytest.mark.parametrize(
    ("colour_type", "channels"),
    [(0, 1), (2, 3), (6, 4)],
)
def test_png_reader_decode_maps_colour_types(
    colour_type: int,
    channels: int,
    png_bytes_builder: PngBytesBuilder,
) -> None:
    data = png_bytes_builder.build(1, 1, colour_type, b"\x00" + bytes(range(channels)))

    assert PngImage(1, 1, channels, (bytes(range(channels)),)) == PngReader().decode(data)


def test_png_reader_decode_joins_split_data_chunks(png_bytes_builder: PngBytesBuilder) -> None:
    compressed = zlib.compress(b"\x00" + IMAGING_PNG_FIRST_ROW)
    data = (
        PNG_SIGNATURE
        + png_bytes_builder.header(3, 1, IMAGING_GREY_COLOUR_TYPE, 8, 0)
        + png_bytes_builder.chunk(b"IDAT", compressed[:4])
        + png_bytes_builder.chunk(b"tEXt", b"ignored")
        + png_bytes_builder.chunk(b"IDAT", compressed[4:])
        + png_bytes_builder.chunk(b"IEND", b"")
    )

    assert PngImage(3, 1, 1, (IMAGING_PNG_FIRST_ROW,)) == PngReader().decode(data)


def test_png_reader_decode_rejects_missing_signature() -> None:
    with pytest.raises(PngReadError, match="not a PNG file"):
        PngReader().decode(b"GIF89a")


def test_png_reader_decode_rejects_missing_end_chunk(png_bytes_builder: PngBytesBuilder) -> None:
    data = PNG_SIGNATURE + png_bytes_builder.header(1, 1, IMAGING_GREY_COLOUR_TYPE, 8, 0) + b"\x00\x00"

    with pytest.raises(PngReadError, match="missing IEND chunk"):
        PngReader().decode(data)


@pytest.mark.parametrize(
    "chunks",
    [b"", b"\x00\x00\x00\x03tEXtabc\x00\x00\x00\x00"],
)
def test_png_reader_decode_rejects_missing_header_chunk(
    chunks: bytes,
    png_bytes_builder: PngBytesBuilder,
) -> None:
    data = PNG_SIGNATURE + chunks + png_bytes_builder.chunk(b"IEND", b"")

    with pytest.raises(PngReadError, match="missing IHDR chunk"):
        PngReader().decode(data)


@pytest.mark.parametrize(
    ("colour_type", "depth", "interlace"),
    [(0, 16, 0), (3, 8, 0), (4, 8, 0), (0, 8, 1)],
)
def test_png_reader_decode_rejects_unsupported_format(
    colour_type: int,
    depth: int,
    interlace: int,
    png_bytes_builder: PngBytesBuilder,
) -> None:
    data = png_bytes_builder.build(1, 1, colour_type, b"\x00\x00", depth=depth, interlace=interlace)

    with pytest.raises(
        PngReadError,
        match=f"unsupported PNG: bit depth {depth}, colour type {colour_type}, interlace {interlace}",
    ):
        PngReader().decode(data)


@pytest.mark.parametrize("filter_type", [5, 255])
def test_png_reader_decode_rejects_unknown_filter(filter_type: int, png_bytes_builder: PngBytesBuilder) -> None:
    data = png_bytes_builder.build(1, 1, IMAGING_GREY_COLOUR_TYPE, bytes([filter_type, 0]))

    with pytest.raises(PngReadError, match=f"unknown PNG filter {filter_type}"):
        PngReader().decode(data)
