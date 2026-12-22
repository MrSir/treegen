import math

import pytest
import pytest_mock

from treegen.services.skeleton.gnarl_offsets import GnarlOffsets
from treegen.services.species.species_parameters import Gnarl


@pytest.mark.parametrize("distance", [0.0, 0.5, 100.0])
def test_at_is_zero_without_gnarl(distance: float, mocker: pytest_mock.MockerFixture) -> None:
    rng = mocker.MagicMock()

    assert (0.0, 0.0, 0.0) == GnarlOffsets(None, rng).at(distance, (0.0, 0.0, 1.0))
    rng.uniform.assert_not_called()


@pytest.mark.parametrize(
    ("distance", "expected", "points"),
    [
        (0.0, (0.0, 0.0, 0.0), 1),
        (1.0, (0.5, 0.0, 0.0), 1),
        (2.0, (1.0, 0.0, 0.0), 2),
        (3.0, (0.5, 0.5, 0.0), 2),
        (4.0, (0.0, 1.0, 0.0), 3),
    ],
)
def test_at_interpolates_between_kinks_one_spacing_apart(
    distance: float,
    expected: tuple[float, float, float],
    points: int,
    mocker: pytest_mock.MockerFixture,
) -> None:
    point = mocker.patch.object(
        GnarlOffsets,
        "_point",
        side_effect=[(1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)],
    )

    actual = GnarlOffsets(Gnarl(0.3, 2.0), mocker.MagicMock()).at(distance, (0.0, 0.0, 1.0))

    assert pytest.approx(expected) == actual
    assert [mocker.call(0.3, (0.0, 0.0, 1.0))] * points == point.call_args_list


@pytest.mark.parametrize(
    ("turn", "expected"),
    [(0.0, (0.0, 0.5, 0.0)), (math.pi / 2.0, (-0.5, 0.0, 0.0)), (math.pi, (0.0, -0.5, 0.0))],
)
def test_point_is_one_amplitude_to_the_side_of_the_heading(
    turn: float,
    expected: tuple[float, float, float],
    mocker: pytest_mock.MockerFixture,
) -> None:
    rng = mocker.MagicMock()
    rng.uniform.return_value = turn

    actual = GnarlOffsets(Gnarl(0.5, 1.0), rng)._point(0.5, (0.0, 0.0, 1.0))

    assert pytest.approx(expected, abs=1e-12) == actual
    rng.uniform.assert_called_once_with(0.0, 2.0 * math.pi)
