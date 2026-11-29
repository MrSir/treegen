import dataclasses

from treegen.services.generation.tree_generator import TreeGeneration
from treegen.services.meshing.mesh_data import MeshPart, TreeMeshData
from treegen.services.review.lod_report import create_lod_report_formatter
from treegen.services.skeleton.branch_skeleton import BranchSkeleton, SkeletonNode
from treegen.services.species.species_parameters import SpeciesParameters


def test_format_reports_each_lod_against_its_budgets(example_parameters: SpeciesParameters) -> None:
    skeleton = BranchSkeleton(
        (
            SkeletonNode((0.0, 0.0, 0.0), 0.3, -1, 0, 0.0),
            SkeletonNode((0.0, 0.0, 4.0), 0.2, 0, 0, 4.0),
            SkeletonNode((0.0, 0.0, 4.0), 0.1, 1, 1, 4.0),
            SkeletonNode((1.0, 0.0, 4.0), 0.05, 2, 1, 5.0),
        ),
    )
    card_triangles = ((0, 1, 2), (0, 2, 3))
    full_cards = MeshPart(
        positions=((0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (2.0, 0.0, 2.0), (0.0, 0.0, 2.0)),
        triangles=card_triangles,
    )
    half_cards = MeshPart(
        positions=((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 0.0, 1.0), (0.0, 0.0, 1.0)),
        triangles=card_triangles,
    )
    generation = TreeGeneration(
        skeleton,
        (
            TreeMeshData(0, MeshPart(triangles=((0, 1, 2), (0, 2, 3))), full_cards, frozenset({0, 2})),
            TreeMeshData(1, MeshPart(triangles=((0, 1, 2),)), half_cards, frozenset({0})),
        ),
    )
    parameters = dataclasses.replace(example_parameters, lod_budgets=(10, 2, 1, 1), card_area_budgets=(3.0,))

    report = create_lod_report_formatter().format(parameters, generation)

    expected = "\n".join([
        "example_broadleaf, height 4.00 m, 2 branches, crown side silhouette 2.0 m2",
        "LOD    triangles   budget    bark   cards  card share  branches   card m2  x silh.  budget  status",
        "LOD0           4       10       2       2      50.0%          2       4.0    2.00x    3.0x  within budget",
        "LOD1           3        2       1       2      66.7%          1       1.0    0.50x       -  OVER BUDGET",
    ])
    assert expected == report
