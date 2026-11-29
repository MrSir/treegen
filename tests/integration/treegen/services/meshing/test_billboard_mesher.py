import math

import pytest

from treegen.constants import BILLBOARD_FIN_ROWS, BILLBOARD_FINS
from treegen.services.geometry import vector_math
from treegen.services.meshing.billboard_mesher import BillboardFrame, BillboardMesher


def test_mesh_builds_front_facing_fins_around_frame() -> None:
    frame = BillboardFrame(axis=(1.0, 2.0), base=0.5, height=3.0, radius=2.0)

    mesh = BillboardMesher().mesh(frame)

    assert len(BILLBOARD_FINS) * BILLBOARD_FIN_ROWS * 2 == mesh.triangle_count
    assert all(0.5 <= position[2] <= 3.5 for position in mesh.positions) is True
    assert {0.0, 2.0} == {round(math.hypot(position[0] - 1.0, position[1] - 2.0), 9) for position in mesh.positions}
    assert (
        all(
            vector_math.dot(
                vector_math.cross(
                    vector_math.subtract(mesh.positions[second], mesh.positions[first]),
                    vector_math.subtract(mesh.positions[third], mesh.positions[first]),
                ),
                mesh.normals[first],
            )
            > 0.0
            for first, second, third in mesh.triangles
        )
        is True
    )
    assert [0.0] * len(mesh.normals) == pytest.approx([normal[2] for normal in mesh.normals])
