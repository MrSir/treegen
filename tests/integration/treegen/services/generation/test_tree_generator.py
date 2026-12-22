import dataclasses

from tests.constants import GENERATION_SEED, INTEGRATION_OTHER_SEED
from treegen.constants import LOD_COUNT, MAX_CARD_TRIANGLE_SHARE
from treegen.services.generation.tree_generator import TreeGeneration, create_tree_generator
from treegen.services.species.species_parameters import BareBranches, SpeciesParameters


def test_generate_meshes_every_lod_within_its_budget(
    example_parameters: SpeciesParameters,
    example_generation: TreeGeneration,
) -> None:
    assert list(range(LOD_COUNT)) == [lod.lod for lod in example_generation.lods]
    assert (
        all(
            lod.triangle_count <= budget
            for lod, budget in zip(example_generation.lods, example_parameters.lod_budgets, strict=True)
        )
        is True
    )
    assert all(lod.card_share <= MAX_CARD_TRIANGLE_SHARE for lod in example_generation.lods) is True
    assert all(lod.card_triangle_count > 0 for lod in example_generation.lods) is True


def test_generate_keeps_every_branch_at_lod0_and_drops_branches_progressively(
    example_generation: TreeGeneration,
) -> None:
    branch_ids = [lod.branch_ids for lod in example_generation.lods]

    assert frozenset(branch.identifier for branch in example_generation.skeleton.branches()) == branch_ids[0]
    assert all(finer >= coarser for finer, coarser in zip(branch_ids, branch_ids[1:])) is True
    assert len(branch_ids[-1]) < len(branch_ids[0])


def test_generate_is_deterministic_per_seed(
    example_parameters: SpeciesParameters,
    example_generation: TreeGeneration,
) -> None:
    generator = create_tree_generator()

    assert example_generation == generator.generate(example_parameters, GENERATION_SEED)
    assert example_generation != generator.generate(example_parameters, INTEGRATION_OTHER_SEED)


def test_generate_reuses_given_skeleton(
    example_parameters: SpeciesParameters,
    example_generation: TreeGeneration,
) -> None:
    actual = create_tree_generator().generate(example_parameters, INTEGRATION_OTHER_SEED, example_generation.skeleton)

    assert example_generation.skeleton is actual.skeleton
    assert [lod.branch_ids for lod in example_generation.lods][0] == actual.lods[0].branch_ids


def test_generate_places_no_cards_on_bare_twigs(
    example_parameters: SpeciesParameters,
    example_generation: TreeGeneration,
) -> None:
    levels = example_parameters.branch_levels
    bare_top = dataclasses.replace(levels[-1], bare=BareBranches(below=1.0, length=1.0))
    parameters = dataclasses.replace(example_parameters, branch_levels=(*levels[:-1], bare_top))

    actual = create_tree_generator().generate(parameters, GENERATION_SEED, example_generation.skeleton)

    assert [0] * LOD_COUNT == [lod.card_triangle_count for lod in actual.lods]


def test_generate_applies_the_trunk_ring_density_to_the_given_lods_only(
    example_parameters: SpeciesParameters,
    example_generation: TreeGeneration,
) -> None:
    trunk = dataclasses.replace(example_parameters.trunk, segments_per_metre=(4.0,))

    generation = create_tree_generator().generate(
        dataclasses.replace(example_parameters, trunk=trunk),
        GENERATION_SEED,
    )

    assert generation.lods[0].triangle_count <= example_parameters.lod_budgets[0]
    assert generation.lods[0].bark != example_generation.lods[0].bark
    assert generation.lods[1:] == example_generation.lods[1:]
