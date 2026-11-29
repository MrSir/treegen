import pathlib

import pytest
import pytest_mock

from tests.unit.treegen.services.imaging.conftest import PngBytesBuilder
from treegen.services.imaging.png_writer import PngWriter


@pytest.mark.parametrize(
    ("channels", "colour_type", "rows"),
    [
        (1, 0, (bytes([1, 2]), bytes([3, 4]))),
        (3, 2, (bytes([1, 2, 3, 4, 5, 6]), bytearray([7, 8, 9, 10, 11, 12]))),
        (4, 6, (bytes(range(8)), bytes(range(8, 16)))),
    ],
)
def test_png_writer_encode(
    channels: int,
    colour_type: int,
    rows: tuple[bytes | bytearray, ...],
    png_bytes_builder: PngBytesBuilder,
) -> None:
    filtered = b"".join(b"\x00" + bytes(row) for row in rows)

    assert png_bytes_builder.build(2, 2, colour_type, filtered) == PngWriter().encode(2, 2, channels, rows)


@pytest.mark.parametrize("channels", [0, 2, 5])
def test_png_writer_encode_rejects_unsupported_channels(channels: int) -> None:
    with pytest.raises(ValueError, match=f"PNG channel count {channels} is not one of"):
        PngWriter().encode(1, 1, channels, (bytes(channels),))


@pytest.mark.parametrize(
    "rows",
    [(bytes(3),), (bytes(3), bytes(3), bytes(3)), (bytes(3), bytes(2))],
)
def test_png_writer_encode_rejects_mismatched_rows(rows: tuple[bytes, ...]) -> None:
    with pytest.raises(ValueError, match="PNG rows do not match 1 x 2 x 3"):
        PngWriter().encode(1, 2, 3, rows)


def test_png_writer_write(tmp_path: pathlib.Path, mocker: pytest_mock.MockerFixture) -> None:
    encode = mocker.patch("treegen.services.imaging.png_writer.PngWriter.encode", return_value=b"encoded")
    path = tmp_path / "out.png"

    PngWriter().write(path, 1, 1, 3, (bytes(3),))

    assert b"encoded" == path.read_bytes()
    encode.assert_called_once_with(1, 1, 3, (bytes(3),))
