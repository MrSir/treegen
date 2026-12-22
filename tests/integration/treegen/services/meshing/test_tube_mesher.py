import math

import pytest

from treegen.services.lod.lod_settings import LodSettings, TubeResolution
from treegen.services.meshing.tube_mesher import TubeMesher
from treegen.services.skeleton.branch_skeleton import BranchSkeleton, SkeletonNode
from treegen.services.species.species_parameters import UvScales


def test_mesh_wraps_branch_in_rings_at_resolution() -> None:
    skeleton = BranchSkeleton(
        (
            SkeletonNode((0.0, 0.0, 0.0), 0.5, -1, 0, 0.0),
            SkeletonNode((0.0, 0.0, 2.0), 0.5, 0, 0, 2.0),
        ),
    )
    resolution = TubeResolution(LodSettings(0, 4, 1.0, 1.0), 0.5)

    mesh = TubeMesher().mesh(skeleton, skeleton.branches(), resolution, UvScales(2.0, 0.5, 1.0))

    assert resolution.triangles(skeleton.branches()[0]) == mesh.triangle_count
    assert 15 == len(mesh.positions)
    assert [0.0] * 5 + [1.0] * 5 + [2.0] * 5 == pytest.approx([position[2] for position in mesh.positions])
    assert [0.5] * 15 == pytest.approx([math.hypot(position[0], position[1]) for position in mesh.positions])
    assert [(0.5 * segment, 0.5 * ring) for ring in range(3) for segment in range(5)] == list(mesh.uvs)
    assert all(vertex < len(mesh.positions) for triangle in mesh.triangles for vertex in triangle) is True


@pytest.mark.parametrize(("trunk_density", "rings"), [(None, 3), (3.0, 7), (0.1, 2)])
def test_mesh_rings_the_trunk_at_its_own_density(trunk_density: float | None, rings: int) -> None:
    skeleton = BranchSkeleton(
        (
            SkeletonNode((0.0, 0.0, 0.0), 0.5, -1, 0, 0.0),
            SkeletonNode((0.0, 0.0, 2.0), 0.5, 0, 0, 2.0),
        ),
    )
    resolution = TubeResolution(LodSettings(0, 4, 1.0, 1.0), 0.5, trunk_density)

    mesh = TubeMesher().mesh(skeleton, skeleton.branches(), resolution, UvScales(2.0, 0.5, 1.0))

    assert rings * 5 == len(mesh.positions)
    assert resolution.triangles(skeleton.branches()[0]) == mesh.triangle_count
