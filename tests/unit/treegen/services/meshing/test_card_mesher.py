import pytest_mock

from treegen.services.meshing.card_mesher import CardMesher
from treegen.services.meshing.card_placer import LeafCard


def test_mesh_adds_every_card_and_builds(mocker: pytest_mock.MockerFixture, leaf_card: LeafCard) -> None:
    builder_class = mocker.patch("treegen.services.meshing.card_mesher.MeshPartBuilder")
    add_card = mocker.patch.object(CardMesher, "_add_card")
    other = mocker.MagicMock()

    actual = CardMesher().mesh([leaf_card, other])

    assert builder_class.return_value.build.return_value == actual
    builder_class.assert_called_once()
    builder_class.return_value.build.assert_called_once()
    assert [
        mocker.call(builder_class.return_value, leaf_card),
        mocker.call(builder_class.return_value, other),
    ] == add_card.call_args_list


def test_add_card_adds_quad_with_wind_weights(mocker: pytest_mock.MockerFixture, leaf_card: LeafCard) -> None:
    builder = mocker.MagicMock()
    builder.vertex_count = 4

    CardMesher._add_card(builder, leaf_card)

    assert [
        mocker.call((0.0, 0.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0), 0.0),
        mocker.call((2.0, 0.0, 0.0), (0.0, -1.0, 0.0), (1.0, 0.0), 0.0),
        mocker.call((2.0, 0.0, 2.0), (0.0, -1.0, 0.0), (1.0, 1.0), 1.0),
        mocker.call((0.0, 0.0, 2.0), (0.0, -1.0, 0.0), (0.0, 1.0), 1.0),
    ] == builder.add_vertex.call_args_list
    assert [mocker.call(4, 5, 6), mocker.call(4, 6, 7)] == builder.add_triangle.call_args_list
