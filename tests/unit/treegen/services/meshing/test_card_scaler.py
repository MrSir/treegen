from dataclasses import replace

import pytest_mock

from treegen.services.meshing.card_placer import LeafCard
from treegen.services.meshing.card_scaler import CardScaler


def test_scale_returns_cards_unchanged_for_unit_factor(mocker: pytest_mock.MockerFixture, leaf_card: LeafCard) -> None:
    scaled = mocker.patch.object(CardScaler, "_scaled")

    assert (leaf_card,) == CardScaler().scale(iter([leaf_card]), 1.0)
    scaled.assert_not_called()


def test_scale_scales_each_card(mocker: pytest_mock.MockerFixture, leaf_card: LeafCard) -> None:
    first = mocker.MagicMock()
    second = mocker.MagicMock()
    scaled = mocker.patch.object(CardScaler, "_scaled", side_effect=[first, second])

    assert (first, second) == CardScaler().scale([leaf_card, leaf_card], 2.0)
    assert [mocker.call(leaf_card, 2.0), mocker.call(leaf_card, 2.0)] == scaled.call_args_list


def test_scaled_scales_corners_about_base_midpoint(leaf_card: LeafCard) -> None:
    expected = replace(
        leaf_card,
        corners=((-1.0, 0.0, 0.0), (3.0, 0.0, 0.0), (3.0, 0.0, 4.0), (-1.0, 0.0, 4.0)),
    )

    assert expected == CardScaler._scaled(leaf_card, 2.0)
