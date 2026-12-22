import pytest
import pytest_mock

from treegen.services.meshing.tube_mesher import TubeMesher, TubeRing
from treegen.services.skeleton.branch_skeleton import Branch, BranchSkeleton, SkeletonNode
from treegen.services.species.species_parameters import BarkUvMapping


def test_mesh_meshes_every_branch_and_builds(mocker: pytest_mock.MockerFixture) -> None:
    builder_class = mocker.patch("treegen.services.meshing.tube_mesher.MeshPartBuilder")
    mesh_branch = mocker.patch.object(TubeMesher, "_mesh_branch")
    skeleton = mocker.MagicMock()
    first = mocker.MagicMock()
    second = mocker.MagicMock()
    resolution = mocker.MagicMock()
    uv_scales = mocker.MagicMock()

    actual = TubeMesher().mesh(skeleton, iter([first, second]), resolution, uv_scales)

    assert builder_class.return_value.build.return_value == actual
    builder_class.assert_called_once()
    assert [
        mocker.call(builder_class.return_value, skeleton, first, resolution, uv_scales),
        mocker.call(builder_class.return_value, skeleton, second, resolution, uv_scales),
    ] == mesh_branch.call_args_list


def test_mesh_branch_skips_degenerate_branch(mocker: pytest_mock.MockerFixture) -> None:
    rings = mocker.patch.object(TubeMesher, "_rings")
    add_ring_triangles = mocker.patch.object(TubeMesher, "_add_ring_triangles")
    builder = mocker.MagicMock()
    branch = Branch(identifier=0, level=0, node_indices=(0,), parent_branch=-1, length=0.0, base_radius=1.0)

    TubeMesher()._mesh_branch(builder, mocker.MagicMock(), branch, mocker.MagicMock(), mocker.MagicMock())

    rings.assert_not_called()
    add_ring_triangles.assert_not_called()
    builder.add_vertex.assert_not_called()


def test_mesh_branch_adds_rings_and_triangles(mocker: pytest_mock.MockerFixture) -> None:
    first_ring = TubeRing((0.0, 0.0, 0.0), 1.0, 0.0)
    second_ring = TubeRing((0.0, 0.0, 2.0), 0.5, 2.0)
    first_frame = ((0.0, 0.0, 1.0), (1.0, 0.0, 0.0))
    second_frame = ((0.0, 0.0, 1.0), (0.0, 1.0, 0.0))
    rings = mocker.patch.object(TubeMesher, "_rings", return_value=[first_ring, second_ring])
    frames = mocker.patch.object(TubeMesher, "_frames", return_value=[first_frame, second_frame])
    add_ring = mocker.patch.object(TubeMesher, "_add_ring")
    add_ring_triangles = mocker.patch.object(TubeMesher, "_add_ring_triangles")
    builder = mocker.MagicMock()
    builder.vertex_count = 7
    skeleton = mocker.MagicMock()
    resolution = mocker.MagicMock()
    resolution.spans.return_value = 1
    resolution.ring_segments.return_value = 5
    uv_scales = mocker.MagicMock()
    branch = Branch(identifier=3, level=2, node_indices=(0, 1), parent_branch=0, length=2.0, base_radius=0.8)

    TubeMesher()._mesh_branch(builder, skeleton, branch, resolution, uv_scales)

    rings.assert_called_once_with(skeleton, branch, 1)
    resolution.spans.assert_called_once_with(2.0, 2)
    resolution.ring_segments.assert_called_once_with(0.8)
    uv_scales.bark_mapping.assert_called_once_with(2)
    frames.assert_called_once_with([(0.0, 0.0, 0.0), (0.0, 0.0, 2.0)])
    mapping = uv_scales.bark_mapping.return_value
    assert [
        mocker.call(builder, first_ring, first_frame[0], first_frame[1], 5, mapping),
        mocker.call(builder, second_ring, second_frame[0], second_frame[1], 5, mapping),
    ] == add_ring.call_args_list
    add_ring_triangles.assert_called_once_with(builder, 7, 2, 5)


def test_rings_interpolates_radius_and_length_along_branch() -> None:
    skeleton = BranchSkeleton(
        (
            SkeletonNode((9.0, 9.0, 9.0), 9.0, -1, 0, 0.0),
            SkeletonNode((0.0, 0.0, 0.0), 1.0, -1, 0, 1.0),
            SkeletonNode((0.0, 0.0, 2.0), 0.5, 1, 0, 3.0),
        ),
    )
    branch = Branch(identifier=1, level=0, node_indices=(1, 2), parent_branch=-1, length=2.0, base_radius=1.0)

    expected = [
        TubeRing((0.0, 0.0, 0.0), 1.0, 1.0),
        TubeRing((0.0, 0.0, 1.0), 0.75, 2.0),
        TubeRing((0.0, 0.0, 2.0), 0.5, 3.0),
    ]
    assert expected == TubeMesher._rings(skeleton, branch, 2)


def test_rings_clamps_upper_node_for_single_node_branch() -> None:
    skeleton = BranchSkeleton((SkeletonNode((1.0, 2.0, 3.0), 0.4, -1, 0, 0.5),))
    branch = Branch(identifier=0, level=0, node_indices=(0,), parent_branch=-1, length=0.0, base_radius=0.4)

    assert [TubeRing((1.0, 2.0, 3.0), 0.4, 0.5)] * 2 == TubeMesher._rings(skeleton, branch, 1)


def test_frames_transports_normal_along_straight_line() -> None:
    expected = [((0.0, 0.0, 1.0), (0.0, 1.0, 0.0))] * 3

    assert expected == TubeMesher._frames([(0.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 0.0, 2.0)])


def test_frames_replaces_normal_parallel_to_tangent() -> None:
    actual = TubeMesher._frames([(0.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)])

    half = 0.5**0.5
    expected = [
        ((0.0, 0.0, 1.0), (0.0, 1.0, 0.0)),
        ((0.0, 1.0, 0.0), (0.0, 0.0, -1.0)),
        ((0.0, half, -half), (0.0, -half, -half)),
    ]
    assert [(pytest.approx(tangent), pytest.approx(normal)) for tangent, normal in expected] == actual


def test_add_ring_adds_vertices_around_ring(mocker: pytest_mock.MockerFixture) -> None:
    builder = mocker.MagicMock()

    TubeMesher._add_ring(
        builder,
        TubeRing((0.0, 0.0, 1.0), 2.0, 3.0),
        (0.0, 0.0, 1.0),
        (1.0, 0.0, 0.0),
        4,
        BarkUvMapping(0.5, 1.0, 0.5),
    )

    radials = [(1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (-1.0, 0.0, 0.0), (0.0, -1.0, 0.0), (1.0, 0.0, 0.0)]
    positions = [(2.0, 0.0, 1.0), (0.0, 2.0, 1.0), (-2.0, 0.0, 1.0), (0.0, -2.0, 1.0), (2.0, 0.0, 1.0)]
    uvs = [(0.5, 1.5), (0.75, 1.5), (1.0, 1.5), (1.25, 1.5), (1.5, 1.5)]
    assert [
        (pytest.approx(position), pytest.approx(radial), pytest.approx(uv))
        for position, radial, uv in zip(positions, radials, uvs)
    ] == [call.args for call in builder.add_vertex.call_args_list]


def test_add_ring_triangles_stitches_consecutive_rings(mocker: pytest_mock.MockerFixture) -> None:
    builder = mocker.MagicMock()

    TubeMesher._add_ring_triangles(builder, 10, 3, 2)

    assert [
        mocker.call(10, 11, 14),
        mocker.call(10, 14, 13),
        mocker.call(11, 12, 15),
        mocker.call(11, 15, 14),
        mocker.call(13, 14, 17),
        mocker.call(13, 17, 16),
        mocker.call(14, 15, 18),
        mocker.call(14, 18, 17),
    ] == builder.add_triangle.call_args_list
