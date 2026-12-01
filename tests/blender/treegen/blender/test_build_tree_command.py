from dataclasses import dataclass
from pathlib import Path
from typing import Any

import bpy
import numpy
import pytest

from tests.blender.tree_builds import BuiltTree, TreeBuilds
from tests.constants import (
    BLENDER_EDIT_TIP_OFFSET,
    BLENDER_EDITED_BRANCH_LEVEL,
    BLENDER_EDITED_SPECIES,
    BLENDER_MESH_POSITION_TOLERANCE,
    BLENDER_OTHER_SEED,
    BLENDER_REFERENCE_SEED,
    BLENDER_ROUND_TRIP_TOLERANCE,
    BLENDER_TREES_FOLDER,
)
from treegen.blender.blend_file import create_blend_file
from treegen.blender.skeleton_curves import create_skeleton_curves
from treegen.constants import BRANCH_CURVE_PREFIX, LOD_COUNT
from treegen.services.generation.tree_generator import TreeGeneration, TreeGenerator
from treegen.services.meshing.mesh_data import TreeMeshData
from treegen.services.meshing.mesh_merger import MeshMerger
from treegen.services.skeleton.branch_skeleton import Branch, BranchSkeleton
from treegen.services.species.species_parameters import SpeciesParameters


@dataclass(frozen=True)
class EditRun:
    branch: Branch
    edited_skeleton: BranchSkeleton
    expected: TreeGeneration
    rebuild: BuiltTree


def lod_meshes(built: BuiltTree) -> list[tuple[int, tuple[int, ...], Any]]:
    snapshots = [built.snapshot.meshes[built.folder.lod_asset_name(lod)] for lod in range(LOD_COUNT)]
    return [(snapshot.triangle_count, snapshot.slot_triangles, snapshot.positions) for snapshot in snapshots]


def core_meshes(generation: TreeGeneration) -> list[tuple[int, tuple[int, int], Any]]:
    return [
        (
            core.triangle_count,
            (core.bark_triangle_count, core.card_triangle_count),
            pytest.approx(core_positions(core), abs=BLENDER_MESH_POSITION_TOLERANCE),
        )
        for core in generation.lods
    ]


def core_positions(core: TreeMeshData) -> Any:
    return numpy.array(MeshMerger().merge([core.bark, core.cards]).positions)


def edited_branch(generation: TreeGeneration) -> Branch:
    shared = set.intersection(*(set(lod.branch_ids) for lod in generation.lods))
    candidates = [
        branch
        for branch in generation.skeleton.branches()
        if branch.identifier in shared and branch.level == BLENDER_EDITED_BRANCH_LEVEL
    ]
    return max(candidates, key=lambda branch: len(branch.node_indices))


def move_tip(path: Path, branch: Branch) -> BranchSkeleton:
    blend_file = create_blend_file()
    blend_file.open(path)
    tip = bpy.data.objects[f"{BRANCH_CURVE_PREFIX}{branch.identifier:05d}"].data.splines[0].points[-1]
    tip.co = (*(value + offset for value, offset in zip(tip.co[:3], BLENDER_EDIT_TIP_OFFSET, strict=True)), tip.co[3])
    blend_file.save(path)
    return create_skeleton_curves().read()


@pytest.fixture(scope="module")
def edit_run(
    tmp_path_factory: pytest.TempPathFactory,
    tree_builds: TreeBuilds,
    tree_generator: TreeGenerator,
    example_parameters: SpeciesParameters,
    reference_generation: TreeGeneration,
) -> EditRun:
    folder = tree_builds.species_folder(tmp_path_factory.mktemp(BLENDER_TREES_FOLDER), BLENDER_EDITED_SPECIES)
    original = tree_builds.build(folder, BLENDER_REFERENCE_SEED)
    branch = edited_branch(reference_generation)
    edited_skeleton = move_tip(original.folder.blend_path, branch)
    return EditRun(
        branch=branch,
        edited_skeleton=edited_skeleton,
        expected=tree_generator.generate(example_parameters, BLENDER_REFERENCE_SEED, edited_skeleton),
        rebuild=tree_builds.build(folder, BLENDER_OTHER_SEED, True),
    )


def test_run_builds_every_lod_like_the_core(built_example: BuiltTree, reference_generation: TreeGeneration) -> None:
    assert core_meshes(reference_generation) == lod_meshes(built_example)


def test_run_from_blend_reads_the_moved_tip(edit_run: EditRun, reference_generation: TreeGeneration) -> None:
    tip = edit_run.branch.node_indices[-1]
    original = reference_generation.skeleton.nodes[tip].position
    moved = tuple(value + offset for value, offset in zip(original, BLENDER_EDIT_TIP_OFFSET, strict=True))

    assert pytest.approx(moved, abs=BLENDER_ROUND_TRIP_TOLERANCE) == edit_run.edited_skeleton.nodes[tip].position


def test_run_from_blend_rebuilds_the_edited_skeleton_like_the_core(edit_run: EditRun) -> None:
    assert core_meshes(edit_run.expected) == lod_meshes(edit_run.rebuild)
