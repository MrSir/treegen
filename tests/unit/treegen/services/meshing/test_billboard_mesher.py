import math

import pytest
import pytest_mock

from treegen.services.geometry.vector_math import Vector3
from treegen.services.meshing.billboard_mesher import BillboardFrame, BillboardFrameMeasure, BillboardMesher
from treegen.services.meshing.mesh_data import MeshPart, TreeMeshData


def test_billboard_frame_centre_is_mid_height_on_axis() -> None:
    assert (1.0, 2.0, 5.0) == BillboardFrame((1.0, 2.0), 3.0, 4.0, 6.0).centre()


def test_measure_spans_bark_and_card_positions() -> None:
    tree_mesh_data = TreeMeshData(
        0,
        MeshPart(positions=((0.0, 0.0, 1.0), (3.0, 4.0, 2.0))),
        MeshPart(positions=((1.0, 0.0, 5.0),)),
    )

    actual = BillboardFrameMeasure().measure(tree_mesh_data, [0.0, 0.0, 9.0])

    assert BillboardFrame((0.0, 0.0), 1.0, 4.0, 5.0) == actual


def test_mesh_adds_every_fin_and_builds(mocker: pytest_mock.MockerFixture) -> None:
    builder_class = mocker.patch("treegen.services.meshing.billboard_mesher.MeshPartBuilder")
    add_fin = mocker.patch.object(BillboardMesher, "_add_fin")
    frame = BillboardFrame((0.0, 0.0), 0.0, 1.0, 1.0)

    actual = BillboardMesher().mesh(frame)

    assert builder_class.return_value.build.return_value == actual
    builder_class.assert_called_once()
    assert [
        (builder_class.return_value, frame, pytest.approx(math.pi), (0.0, 1.0, 0.0), 0.25, 0.0),
        (builder_class.return_value, frame, pytest.approx(5.0 * math.pi / 3.0), (0.0, 1.0, 0.0), 0.25, 0.5),
        (builder_class.return_value, frame, pytest.approx(math.pi / 3.0), (-1.0, 0.0, 0.0), 0.75, 1.0),
    ] == [call.args for call in add_fin.call_args_list]


@pytest.mark.parametrize(
    ("normal", "expected_triangles"),
    [
        ((0.0, 1.0, 0.0), [(8, 11, 10), (8, 10, 9)]),
        ((0.0, -1.0, 0.0), [(8, 9, 10), (8, 10, 11)]),
    ],
)
def test_add_fin_adds_rows_wound_towards_normal(
    normal: Vector3,
    expected_triangles: list[tuple[int, int, int]],
    mocker: pytest_mock.MockerFixture,
) -> None:
    corners = (
        ((0.0, 0.0, 0.0), (0.0, 0.0)),
        ((1.0, 0.0, 0.0), (1.0, 0.0)),
        ((1.0, 0.0, 1.0), (1.0, 1.0)),
        ((0.0, 0.0, 1.0), (0.0, 1.0)),
    )
    fin_normal = mocker.patch.object(BillboardMesher, "_fin_normal", return_value=normal)
    row_corners = mocker.patch.object(BillboardMesher, "_row_corners", return_value=corners)
    builder = mocker.MagicMock()
    builder.vertex_count = 8
    frame = BillboardFrame((0.0, 0.0), 0.0, 3.0, 1.0)

    BillboardMesher()._add_fin(builder, frame, 0.0, (0.0, 1.0, 0.0), 0.25, 0.5)

    fin_normal.assert_called_once_with((1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    assert [mocker.call(frame, (1.0, 0.0, 0.0), row, 0.25, 0.5) for row in range(3)] == row_corners.call_args_list
    assert [mocker.call(position, normal, uv) for position, uv in corners] * 3 == builder.add_vertex.call_args_list
    assert [mocker.call(*triangle) for triangle in expected_triangles] * 3 == builder.add_triangle.call_args_list


@pytest.mark.parametrize(
    ("view_direction", "expected"),
    [
        ((0.0, 1.0, 0.0), (0.0, -1.0, 0.0)),
        ((0.0, -1.0, 0.0), (0.0, 1.0, 0.0)),
        ((-1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
    ],
)
def test_fin_normal_faces_away_from_view_direction(view_direction: Vector3, expected: Vector3) -> None:
    assert expected == BillboardMesher._fin_normal((1.0, 0.0, 0.0), view_direction)


def test_row_corners_spans_axis_to_rim_for_row() -> None:
    frame = BillboardFrame((1.0, 2.0), 0.0, 3.0, 2.0)

    expected = (
        ((1.0, 2.0, 1.0), (0.25, 1 / 3)),
        ((3.0, 2.0, 1.0), (0.5, 1 / 3)),
        ((3.0, 2.0, 2.0), (0.5, 2 / 3)),
        ((1.0, 2.0, 2.0), (0.25, 2 / 3)),
    )
    assert expected == BillboardMesher._row_corners(frame, (1.0, 0.0, 0.0), 1, 0.25, 0.5)
