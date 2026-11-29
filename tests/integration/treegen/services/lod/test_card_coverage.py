from treegen.services.lod.card_coverage import CardCoverage, create_card_coverage_measure
from treegen.services.meshing.mesh_data import MeshPart, TreeMeshData


def test_measure_compares_card_area_with_lod0_side_silhouette() -> None:
    triangles = ((0, 1, 2), (0, 2, 3))
    full = MeshPart(positions=((0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (2.0, 0.0, 2.0), (0.0, 0.0, 2.0)), triangles=triangles)
    half = MeshPart(positions=((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 0.0, 1.0), (0.0, 0.0, 1.0)), triangles=triangles)
    lods = (TreeMeshData(0, MeshPart(), full), TreeMeshData(1, MeshPart(), half))

    actual = create_card_coverage_measure().measure(lods)

    assert (CardCoverage(4.0, 2.0), CardCoverage(1.0, 2.0)) == actual
