import dataclasses

from treegen.services.meshing.card_mesher import CardMesher
from treegen.services.meshing.card_placer import LeafCard
from treegen.services.meshing.mesh_data import MeshPart


def test_mesh_builds_two_triangles_per_card(leaf_card: LeafCard) -> None:
    raised = dataclasses.replace(leaf_card, corners=tuple((x, y, z + 5.0) for x, y, z in leaf_card.corners))

    mesh = CardMesher().mesh([leaf_card, raised])

    expected = MeshPart(
        positions=leaf_card.corners + raised.corners,
        normals=(leaf_card.normal,) * 8,
        uvs=leaf_card.uvs * 2,
        triangles=((0, 1, 2), (0, 2, 3), (4, 5, 6), (4, 6, 7)),
        wind_weights=(0.0, 0.0, 1.0, 1.0) * 2,
    )
    assert expected == mesh
