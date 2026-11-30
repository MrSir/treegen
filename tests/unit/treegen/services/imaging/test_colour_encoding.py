import pytest

from treegen.services.imaging.colour_encoding import clamp_unit, linear_to_srgb, to_byte


@pytest.mark.parametrize(
    ("value", "expected"),
    [(-0.5, 0.0), (0.0, 0.0), (0.25, 0.25), (1.0, 1.0), (1.5, 1.0)],
)
def test_clamp_unit(value: float, expected: float) -> None:
    assert expected == clamp_unit(value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (-1.0, 0.0),
        (0.0, 0.0),
        (0.002, 0.02584),
        (0.0031308, 0.0031308 * 12.92),
        (0.5, 0.7353569830524495),
        (1.0, 1.0),
        (2.0, 1.0),
    ],
)
def test_linear_to_srgb(value: float, expected: float) -> None:
    assert pytest.approx(expected) == linear_to_srgb(value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [(-0.2, 0), (0.0, 0), (0.5, 128), (0.498, 127), (1.0, 255), (3.0, 255)],
)
def test_to_byte(value: float, expected: int) -> None:
    assert expected == to_byte(value)
