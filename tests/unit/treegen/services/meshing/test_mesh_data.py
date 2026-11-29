import pytest

from treegen.services.meshing.mesh_data import MeshPart, MeshPartBuilder, TreeMeshData


def test_mesh_part_triangle_count_counts_triangles() -> None:
    assert 2 == MeshPart(triangles=((0, 1, 2), (0, 2, 3))).triangle_count


def test_mesh_part_builder_vertex_count_counts_added_vertices() -> None:
    builder = MeshPartBuilder()
    builder.add_vertex((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 0.0))
    builder.add_vertex((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0))

    assert 2 == builder.vertex_count


def test_mesh_part_builder_vertex_count_starts_at_zero() -> None:
    assert 0 == MeshPartBuilder().vertex_count


def test_mesh_part_builder_add_vertex_returns_new_index() -> None:
    builder = MeshPartBuilder()
    builder.add_vertex((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 0.0))

    assert 1 == builder.add_vertex((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0), 0.5)


def test_mesh_part_builder_add_vertex_stores_vertex_with_default_wind_weight() -> None:
    builder = MeshPartBuilder()

    builder.add_vertex((1.0, 2.0, 3.0), (0.0, 0.0, 1.0), (0.5, 0.25))

    assert MeshPart(((1.0, 2.0, 3.0),), ((0.0, 0.0, 1.0),), ((0.5, 0.25),), (), (0.0,)) == builder.build()


def test_mesh_part_builder_add_triangle_stores_triangle() -> None:
    builder = MeshPartBuilder()

    builder.add_triangle(0, 2, 1)

    assert ((0, 2, 1),) == builder.build().triangles


def test_mesh_part_builder_build_returns_mesh_part() -> None:
    builder = MeshPartBuilder()
    builder.add_vertex((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 0.0), 0.1)
    builder.add_vertex((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (1.0, 0.0), 0.2)
    builder.add_vertex((0.0, 1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0), 0.3)
    builder.add_triangle(0, 1, 2)

    expected = MeshPart(
        ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
        ((0.0, 0.0, 1.0), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)),
        ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0)),
        ((0, 1, 2),),
        (0.1, 0.2, 0.3),
    )
    assert expected == builder.build()


def test_tree_mesh_data_bark_triangle_count_returns_bark_triangles() -> None:
    data = TreeMeshData(0, MeshPart(triangles=((0, 1, 2),) * 3), MeshPart(triangles=((0, 1, 2),)))

    assert 3 == data.bark_triangle_count


def test_tree_mesh_data_card_triangle_count_returns_card_triangles() -> None:
    data = TreeMeshData(0, MeshPart(triangles=((0, 1, 2),) * 3), MeshPart(triangles=((0, 1, 2),)))

    assert 1 == data.card_triangle_count


def test_tree_mesh_data_triangle_count_sums_bark_and_cards() -> None:
    data = TreeMeshData(0, MeshPart(triangles=((0, 1, 2),) * 3), MeshPart(triangles=((0, 1, 2),)))

    assert 4 == data.triangle_count


@pytest.mark.parametrize(
    ("bark_triangles", "card_triangles", "expected"),
    [
        (0, 0, 0.0),
        (3, 1, 0.25),
        (0, 2, 1.0),
    ],
)
def test_tree_mesh_data_card_share_returns_card_fraction(
    bark_triangles: int,
    card_triangles: int,
    expected: float,
) -> None:
    data = TreeMeshData(
        0,
        MeshPart(triangles=((0, 1, 2),) * bark_triangles),
        MeshPart(triangles=((0, 1, 2),) * card_triangles),
    )

    assert pytest.approx(expected) == data.card_share


def test_tree_mesh_data_branch_ids_default_to_empty() -> None:
    assert frozenset() == TreeMeshData(0, MeshPart(), MeshPart()).branch_ids
