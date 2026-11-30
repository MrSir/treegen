from treegen.services.meshing.mesh_data import MeshPart
from treegen.services.meshing.mesh_merger import MergedMesh, MeshMerger


def test_merge_returns_empty_mesh_without_parts() -> None:
    assert MergedMesh((), (), (), (), (), ()) == MeshMerger().merge([])


def test_merge_offsets_triangles_and_records_parts() -> None:
    first = MeshPart(
        ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
        ((0.0, 0.0, 1.0),) * 3,
        ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0)),
        ((0, 1, 2),),
        (0.1, 0.2, 0.3),
    )
    second = MeshPart(
        ((0.0, 0.0, 1.0), (1.0, 0.0, 1.0), (0.0, 1.0, 1.0)),
        ((0.0, 1.0, 0.0),) * 3,
        ((0.5, 0.5), (1.0, 0.5), (0.5, 1.0)),
        ((0, 1, 2), (0, 2, 1)),
    )

    expected = MergedMesh(
        first.positions + second.positions,
        first.normals + second.normals,
        first.uvs + second.uvs,
        ((0, 1, 2), (3, 4, 5), (3, 5, 4)),
        (0, 1, 1),
        (0.1, 0.2, 0.3, 0.0, 0.0, 0.0),
    )
    assert expected == MeshMerger().merge(iter([first, second]))
