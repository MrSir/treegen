import math

import pytest
import pytest_mock

from treegen.services.geometry.vector_math import Vector3
from treegen.services.meshing.card_placer import AtlasCell, CardPlacer
from treegen.services.species.species_parameters import LeafCardParameters, UvScales


def test_place_flattens_cards_of_every_twig(
    mocker: pytest_mock.MockerFixture,
    leaf_card_parameters: LeafCardParameters,
    uv_scales: UvScales,
) -> None:
    first_card = mocker.MagicMock()
    second_card = mocker.MagicMock()
    third_card = mocker.MagicMock()
    place_on_twig = mocker.patch.object(
        CardPlacer,
        "_place_on_twig",
        side_effect=[[first_card, second_card], [third_card]],
    )
    skeleton = mocker.MagicMock()
    first_twig = mocker.MagicMock()
    second_twig = mocker.MagicMock()
    rng = mocker.MagicMock()

    actual = CardPlacer().place(skeleton, iter([first_twig, second_twig]), leaf_card_parameters, uv_scales, rng)

    assert (first_card, second_card, third_card) == actual
    assert [
        mocker.call(skeleton, first_twig, leaf_card_parameters, uv_scales, rng),
        mocker.call(skeleton, second_twig, leaf_card_parameters, uv_scales, rng),
    ] == place_on_twig.call_args_list


@pytest.mark.parametrize(
    ("length", "per_metre", "expected_count"),
    [
        (2.0, 1.5, 3),
        (0.01, 1.0, 1),
        (2.0, 0.0, 0),
    ],
)
def test_place_on_twig_places_cards_per_metre(
    length: float,
    per_metre: float,
    expected_count: int,
    mocker: pytest_mock.MockerFixture,
    uv_scales: UvScales,
) -> None:
    polyline_class = mocker.patch("treegen.services.meshing.card_placer.Polyline")
    polyline_class.return_value.length = length
    card = mocker.patch.object(CardPlacer, "_card")
    skeleton = mocker.MagicMock()
    twig = mocker.MagicMock()
    rng = mocker.MagicMock()
    leaf_cards = LeafCardParameters(width=0.5, height=0.4, per_metre=per_metre, tilt=0.0, atlas_grid=2)

    actual = CardPlacer()._place_on_twig(skeleton, twig, leaf_cards, uv_scales, rng)

    assert [card.return_value] * expected_count == actual
    polyline_class.assert_called_once_with(skeleton.points.return_value)
    skeleton.points.assert_called_once_with(twig)
    assert [
        mocker.call(twig, polyline_class.return_value, leaf_cards, uv_scales, (slot, expected_count), rng)
        for slot in range(expected_count)
    ] == card.call_args_list


def test_card_builds_leaf_card_from_sample(
    mocker: pytest_mock.MockerFixture,
    leaf_card_parameters: LeafCardParameters,
    uv_scales: UvScales,
) -> None:
    hung = mocker.patch.object(CardPlacer, "_hung", return_value=(1.0, 0.0, 0.0))
    corners = mocker.patch.object(CardPlacer, "_corners")
    uvs = mocker.patch.object(CardPlacer, "_uvs")
    polyline = mocker.MagicMock()
    polyline.length = 2.0
    polyline.direction.return_value = (0.0, 0.0, 1.0)
    rng = mocker.MagicMock()
    rng.uniform.side_effect = [0.1, 0.0, 0.0, 0.1]
    rng.randrange.side_effect = [1, 3]
    rng.random.return_value = 0.3
    twig = mocker.MagicMock()
    twig.identifier = 9

    actual = CardPlacer()._card(twig, polyline, leaf_card_parameters, uv_scales, (1, 4), rng)

    assert 9 == actual.branch_id
    assert 0.3 == actual.rank
    assert corners.return_value == actual.corners
    assert pytest.approx((0.0, 0.0, -1.0)) == actual.normal
    assert uvs.return_value == actual.uvs
    assert AtlasCell(1, 3) == actual.cell
    polyline.sample.assert_called_once_with(pytest.approx(2.0 * 1.6 / 4))
    polyline.direction.assert_called_once_with(polyline.sample.return_value.segment)
    assert [mocker.call(4), mocker.call(4)] == rng.randrange.call_args_list
    hung_args = hung.call_args.args
    assert pytest.approx((0.0, 1.0, 0.0)) == hung_args[0]
    assert (0.0, 0.0, 1.0) == hung_args[1]
    assert pytest.approx(math.pi / 2.0) == hung_args[2]
    assert hung_args[3] is False
    corner_args = corners.call_args.args
    assert polyline.sample.return_value.position == corner_args[0]
    assert (1.0, 0.0, 0.0) == corner_args[1]
    assert pytest.approx((0.0, -1.0, 0.0)) == corner_args[2]
    assert pytest.approx(0.55) == corner_args[3]
    assert pytest.approx(0.44) == corner_args[4]
    uvs.assert_called_once_with(AtlasCell(1, 3), 4, uv_scales)


@pytest.mark.parametrize(
    ("side", "hang", "expected"),
    [
        ((0.0, 1.0, 0.0), False, (0.0, 1.0, 0.0)),
        ((0.0, -1.0, 0.0), False, (0.0, -1.0, 0.0)),
        ((0.0, 1.0, 0.0), True, (0.0, 1.0, 0.0)),
        ((0.0, -1.0, 0.0), True, (0.0, 1.0, 0.0)),
    ],
)
def test_hung_picks_side_that_tips_card_downward(side: Vector3, hang: bool, expected: Vector3) -> None:
    assert pytest.approx(expected) == CardPlacer._hung(side, (1.0, 0.0, 0.0), math.pi / 2.0, hang)


def test_corners_spans_width_across_anchor_and_height_along_up() -> None:
    expected = ((-1.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 0.0, 3.0), (-1.0, 0.0, 3.0))

    assert expected == CardPlacer._corners((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), 2.0, 3.0)


@pytest.mark.parametrize(
    ("card_width", "expected"),
    [
        (0.25, ((0.34375, 0.5625), (0.40625, 0.5625), (0.40625, 0.6875), (0.34375, 0.6875))),
        (None, ((0.3125, 0.5625), (0.4375, 0.5625), (0.4375, 0.6875), (0.3125, 0.6875))),
    ],
)
def test_uvs_centres_scaled_rect_in_atlas_cell(
    card_width: float | None,
    expected: tuple[tuple[float, float], ...],
) -> None:
    uv_scales = UvScales(bark_around=1.0, bark_along=1.0, card=0.5, card_width=card_width)

    actual = CardPlacer._uvs(AtlasCell(1, 2), 4, uv_scales)

    assert [pytest.approx(uv) for uv in expected] == list(actual)
