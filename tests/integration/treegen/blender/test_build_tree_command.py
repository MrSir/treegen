from typing import Any
from unittest.mock import MagicMock

import pytest

from tests.constants import BUILD_SEED, INTEGRATION_FBX_CONTENT
from treegen.blender.build_tree_command import create_build_tree_command
from treegen.constants import (
    BILLBOARD_COLLECTION,
    COLOUR_MAP_SUFFIX,
    LOD_COLLECTION_PREFIX,
    LOD_COUNT,
    NORMAL_MAP_SUFFIX,
    SEED_PROPERTY,
    SKELETON_COLLECTION,
)
from treegen.services.build.build_request import BuildRequestValidator
from treegen.services.species.species_folder import SpeciesFolder


@pytest.fixture
def built_folder(species_folder: SpeciesFolder) -> SpeciesFolder:
    return SpeciesFolder(species_folder.root.resolve())


@pytest.fixture
def built(blender_modules: dict[str, Any], built_folder: SpeciesFolder) -> MagicMock:
    create_build_tree_command().run(BuildRequestValidator().validate(built_folder.root, BUILD_SEED, False))
    return blender_modules["bpy"]


def asset_names(folder: SpeciesFolder) -> list[str]:
    return [folder.lod_asset_name(lod) for lod in range(LOD_COUNT)] + [folder.billboard_asset_name]


def test_run_exports_every_lod_and_the_billboard(built: MagicMock, built_folder: SpeciesFolder) -> None:
    exported = [call.kwargs["filepath"] for call in built.ops.export_scene.fbx.call_args_list]

    assert [str(built_folder.mesh_export_path(name)) for name in asset_names(built_folder)] == exported
    assert [INTEGRATION_FBX_CONTENT] * len(exported) == [
        built_folder.mesh_export_path(name).read_bytes() for name in asset_names(built_folder)
    ]


def test_run_builds_a_mesh_for_every_lod_and_the_billboard(built: MagicMock, built_folder: SpeciesFolder) -> None:
    assert [call.args[0] for call in built.data.meshes.new.call_args_list] == asset_names(built_folder)


def test_run_makes_the_skeleton_lod_and_billboard_collections(built: MagicMock) -> None:
    expected = [SKELETON_COLLECTION] + [f"{LOD_COLLECTION_PREFIX}{lod}" for lod in range(LOD_COUNT)]

    assert [*expected, BILLBOARD_COLLECTION] == [call.args[0] for call in built.data.collections.new.call_args_list]


def test_run_saves_the_seed_and_both_blend_files(built: MagicMock, built_folder: SpeciesFolder) -> None:
    built.context.scene.__setitem__.assert_called_once_with(SEED_PROPERTY, BUILD_SEED)
    assert [str(built_folder.blend_path), str(built_folder.lods_blend_path)] == [
        call.kwargs["filepath"] for call in built.ops.wm.save_as_mainfile.call_args_list
    ]


def test_run_writes_both_billboard_textures(built: MagicMock, built_folder: SpeciesFolder) -> None:
    textures = [built_folder.billboard_texture_path(suffix) for suffix in (COLOUR_MAP_SUFFIX, NORMAL_MAP_SUFFIX)]

    assert [texture.stem for texture in textures] == [call.args[0] for call in built.data.images.new.call_args_list]
    assert built_folder.export_folder.is_dir() is True


@pytest.mark.usefixtures("blender_modules")
def test_run_prints_each_export_and_the_lod_view(
    built_folder: SpeciesFolder,
    capsys: pytest.CaptureFixture[str],
) -> None:
    size = len(INTEGRATION_FBX_CONTENT)

    create_build_tree_command().run(BuildRequestValidator().validate(built_folder.root, BUILD_SEED, False))

    assert [
        f"treegen: {name} 0 triangles -> {built_folder.mesh_export_path(name)} ({size} bytes)"
        for name in asset_names(built_folder)
    ] + [f"treegen: LOD view -> {built_folder.lods_blend_path}"] == capsys.readouterr().out.splitlines()
