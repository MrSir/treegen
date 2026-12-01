from pathlib import Path

import bpy
import pytest

from tests.blender.scene_snapshot import MeshSnapshot, SceneSnapshotTaker
from tests.blender.tree_builds import BuiltTree
from tests.constants import BLENDER_FBX_SIZE_TOLERANCE
from treegen.blender.blend_file import create_blend_file
from treegen.constants import LOD_COUNT


def reimport(path: Path) -> list[MeshSnapshot]:
    create_blend_file().reset()
    bpy.ops.import_scene.fbx(filepath=str(path))
    return [SceneSnapshotTaker().mesh(scene_object) for scene_object in bpy.data.objects if scene_object.type == "MESH"]


def test_export_round_trips_every_mesh(built_example: BuiltTree) -> None:
    folder = built_example.folder
    names = [folder.lod_asset_name(lod) for lod in range(LOD_COUNT)] + [folder.billboard_asset_name]
    original = built_example.snapshot.meshes

    assert {
        name: [
            (
                name,
                original[name].triangle_count,
                frozenset({3}),
                original[name].slots,
                original[name].slot_triangles,
                pytest.approx(original[name].dimensions, abs=BLENDER_FBX_SIZE_TOLERANCE),
            ),
        ]
        for name in names
    } == {
        name: [
            (mesh.name, mesh.triangle_count, mesh.polygon_sizes, mesh.slots, mesh.slot_triangles, mesh.dimensions)
            for mesh in reimport(folder.mesh_export_path(name))
        ]
        for name in names
    }
