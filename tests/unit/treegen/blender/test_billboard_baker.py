import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import pytest_mock

from tests.constants import ADAPTER_AXIS
from treegen.blender.bake_scene import BakeScene
from treegen.blender.billboard_baker import (
    BillboardBaker,
    PassRenderer,
    RenderPass,
    create_billboard_baker,
    swapped_materials,
)
from treegen.blender.pass_materials import create_pass_materials
from treegen.constants import (
    BARK_SLOT,
    BILLBOARD_SLOT,
    BILLBOARD_VIEW_DIRECTIONS,
    CARDS_SLOT,
    COLOUR_MAP_SUFFIX,
    COLOUR_VIEW_TRANSFORM,
    DATA_VIEW_TRANSFORM,
    NORMAL_MAP_SUFFIX,
)
from treegen.services.meshing.billboard_mesher import BillboardFrame
from treegen.services.species.species_folder import SpeciesFolder

BILLBOARD_BAKER = "treegen.blender.billboard_baker"


def named(mocker: pytest_mock.MockerFixture, name: str) -> MagicMock:
    material = mocker.MagicMock()
    material.name = name
    return material


@pytest.fixture
def mesh(mocker: pytest_mock.MockerFixture) -> MagicMock:
    lod_mesh = mocker.MagicMock()
    lod_mesh.materials = [named(mocker, BARK_SLOT), named(mocker, CARDS_SLOT)]
    return lod_mesh


@pytest.fixture
def replacements(mocker: pytest_mock.MockerFixture) -> dict[str, MagicMock]:
    return {BARK_SLOT: mocker.MagicMock(), CARDS_SLOT: mocker.MagicMock()}


@pytest.fixture
def render_pass(replacements: dict[str, MagicMock]) -> RenderPass:
    return RenderPass(COLOUR_MAP_SUFFIX, True, COLOUR_VIEW_TRANSFORM, replacements)


@pytest.fixture
def renderer_parts(mocker: pytest_mock.MockerFixture) -> dict[str, MagicMock]:
    return {"composer": mocker.MagicMock(), "scene": mocker.MagicMock(), "lod_object": mocker.MagicMock()}


@pytest.fixture
def baker_parts(mocker: pytest_mock.MockerFixture) -> dict[str, MagicMock]:
    names = ("frame_measure", "mesher", "mesh_builder", "pass_materials_factory", "scene_factory", "renderer_factory")
    parts = {name: mocker.MagicMock() for name in names}
    parts["temporary_directory"] = mocker.MagicMock()
    return parts


def test_swapped_materials(mesh: MagicMock, replacements: dict[str, MagicMock]) -> None:
    originals = list(mesh.materials)

    with swapped_materials(mesh, replacements):
        assert [replacements[BARK_SLOT], replacements[CARDS_SLOT]] == mesh.materials

    assert originals == mesh.materials


def test_swapped_materials_restores_after_an_error(mesh: MagicMock, replacements: dict[str, MagicMock]) -> None:
    originals = list(mesh.materials)

    with pytest.raises(RuntimeError), swapped_materials(mesh, replacements):
        raise RuntimeError

    assert originals == mesh.materials


def test_pass_renderer_render(
    render_pass: RenderPass,
    renderer_parts: dict[str, MagicMock],
    species_folder: SpeciesFolder,
    tmp_path: Path,
    mocker: pytest_mock.MockerFixture,
) -> None:
    swapped = mocker.patch(f"{BILLBOARD_BAKER}.swapped_materials")
    render_view = mocker.patch(f"{BILLBOARD_BAKER}.PassRenderer._render_view", side_effect=["front", "side"])
    composer = renderer_parts["composer"]
    lod_object = renderer_parts["lod_object"]
    renderer = PassRenderer(composer, renderer_parts["scene"], lod_object, tmp_path, species_folder)

    assert composer.compose.return_value == renderer.render(render_pass)

    swapped.assert_called_once_with(lod_object.data, render_pass.materials)
    assert [
        mocker.call(render_pass, index, direction) for index, direction in enumerate(BILLBOARD_VIEW_DIRECTIONS)
    ] == render_view.call_args_list
    composer.compose.assert_called_once_with(
        ["front", "side"],
        species_folder.billboard_texture_path(COLOUR_MAP_SUFFIX),
        True,
    )


def test_pass_renderer_render_view(
    render_pass: RenderPass,
    renderer_parts: dict[str, MagicMock],
    species_folder: SpeciesFolder,
    tmp_path: Path,
) -> None:
    scene = renderer_parts["scene"]
    renderer = PassRenderer(renderer_parts["composer"], scene, renderer_parts["lod_object"], tmp_path, species_folder)

    assert scene.render.return_value == renderer._render_view(render_pass, 1, BILLBOARD_VIEW_DIRECTIONS[1])

    scene.render.assert_called_once_with(
        BILLBOARD_VIEW_DIRECTIONS[1],
        True,
        COLOUR_VIEW_TRANSFORM,
        tmp_path / f"{COLOUR_MAP_SUFFIX}_1.png",
    )


def test_bake(
    baker_parts: dict[str, MagicMock],
    species_folder: SpeciesFolder,
    mocker: pytest_mock.MockerFixture,
) -> None:
    render_textures = mocker.patch(f"{BILLBOARD_BAKER}.BillboardBaker._render_textures")
    lod_object = mocker.MagicMock()
    lod_data = mocker.MagicMock()
    collection = mocker.MagicMock()
    frame = baker_parts["frame_measure"].measure.return_value
    mesh_builder = baker_parts["mesh_builder"]

    baked = BillboardBaker(**baker_parts).bake(lod_object, lod_data, ADAPTER_AXIS, species_folder, collection)

    assert mesh_builder.build.return_value == baked
    baker_parts["frame_measure"].measure.assert_called_once_with(lod_data, ADAPTER_AXIS)
    render_textures.assert_called_once_with(lod_object, frame, species_folder)
    baker_parts["mesher"].mesh.assert_called_once_with(frame)
    mesh_builder.build.assert_called_once_with(
        species_folder.billboard_asset_name,
        collection,
        [(baker_parts["mesher"].mesh.return_value, BILLBOARD_SLOT)],
    )


def test_render_textures(
    baker_parts: dict[str, MagicMock],
    billboard_frame: BillboardFrame,
    species_folder: SpeciesFolder,
    tmp_path: Path,
    mocker: pytest_mock.MockerFixture,
) -> None:
    lod_object = mocker.MagicMock()
    baker_parts["temporary_directory"].return_value.__enter__.return_value = str(tmp_path)
    pass_materials = baker_parts["pass_materials_factory"].return_value
    scene = baker_parts["scene_factory"].return_value
    renderer = baker_parts["renderer_factory"].return_value

    BillboardBaker(**baker_parts)._render_textures(lod_object, billboard_frame, species_folder)

    baker_parts["pass_materials_factory"].assert_called_once_with(species_folder)
    baker_parts["scene_factory"].assert_called_once_with(lod_object, billboard_frame)
    baker_parts["renderer_factory"].assert_called_once_with(scene, lod_object, tmp_path, species_folder)
    assert [
        mocker.call(RenderPass(COLOUR_MAP_SUFFIX, True, COLOUR_VIEW_TRANSFORM, pass_materials.colour.return_value)),
        mocker.call(RenderPass(NORMAL_MAP_SUFFIX, False, DATA_VIEW_TRANSFORM, pass_materials.normal.return_value)),
    ] == renderer.render.call_args_list
    baker_parts["temporary_directory"].return_value.__exit__.assert_called_once()
    scene.close.assert_called_once()
    pass_materials.remove.assert_called_once()


def test_render_textures_cleans_up_after_a_failed_render(
    baker_parts: dict[str, MagicMock],
    billboard_frame: BillboardFrame,
    species_folder: SpeciesFolder,
    tmp_path: Path,
    mocker: pytest_mock.MockerFixture,
) -> None:
    baker_parts["temporary_directory"].return_value.__enter__.return_value = str(tmp_path)
    baker_parts["temporary_directory"].return_value.__exit__.return_value = False
    baker_parts["renderer_factory"].return_value.render.side_effect = RuntimeError("render failed")

    with pytest.raises(RuntimeError, match="render failed"):
        BillboardBaker(**baker_parts)._render_textures(mocker.MagicMock(), billboard_frame, species_folder)

    baker_parts["scene_factory"].return_value.close.assert_called_once()
    baker_parts["pass_materials_factory"].return_value.remove.assert_called_once()


@pytest.mark.parametrize("failing_part", ["temporary_directory", "renderer_factory"])
def test_render_textures_cleans_up_after_a_failure_once_the_scene_exists(
    failing_part: str,
    baker_parts: dict[str, MagicMock],
    billboard_frame: BillboardFrame,
    species_folder: SpeciesFolder,
    tmp_path: Path,
    mocker: pytest_mock.MockerFixture,
) -> None:
    baker_parts["temporary_directory"].return_value.__enter__.return_value = str(tmp_path)
    baker_parts["temporary_directory"].return_value.__exit__.return_value = False
    baker_parts[failing_part].side_effect = RuntimeError("step failed")
    cleanup = mocker.MagicMock()
    cleanup.attach_mock(baker_parts["scene_factory"].return_value.close, "close")
    cleanup.attach_mock(baker_parts["pass_materials_factory"].return_value.remove, "remove")

    with pytest.raises(RuntimeError, match="step failed"):
        BillboardBaker(**baker_parts)._render_textures(mocker.MagicMock(), billboard_frame, species_folder)

    assert [mocker.call.close(), mocker.call.remove()] == cleanup.mock_calls
    baker_parts["renderer_factory"].return_value.render.assert_not_called()


def test_render_textures_removes_the_pass_materials_when_the_scene_fails(
    baker_parts: dict[str, MagicMock],
    billboard_frame: BillboardFrame,
    species_folder: SpeciesFolder,
    mocker: pytest_mock.MockerFixture,
) -> None:
    baker_parts["scene_factory"].side_effect = RuntimeError("scene failed")

    with pytest.raises(RuntimeError, match="scene failed"):
        BillboardBaker(**baker_parts)._render_textures(mocker.MagicMock(), billboard_frame, species_folder)

    baker_parts["pass_materials_factory"].return_value.remove.assert_called_once()
    baker_parts["renderer_factory"].assert_not_called()
    baker_parts["temporary_directory"].assert_not_called()


def test_render_textures_cleans_up_nothing_when_the_pass_materials_fail(
    baker_parts: dict[str, MagicMock],
    billboard_frame: BillboardFrame,
    species_folder: SpeciesFolder,
    mocker: pytest_mock.MockerFixture,
) -> None:
    baker_parts["pass_materials_factory"].side_effect = RuntimeError("materials failed")

    with pytest.raises(RuntimeError, match="materials failed"):
        BillboardBaker(**baker_parts)._render_textures(mocker.MagicMock(), billboard_frame, species_folder)

    baker_parts["scene_factory"].assert_not_called()
    baker_parts["temporary_directory"].assert_not_called()
    baker_parts["pass_materials_factory"].return_value.remove.assert_not_called()
    baker_parts["scene_factory"].return_value.close.assert_not_called()


def test_create_billboard_baker(bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    mathutils = mocker.MagicMock()
    modules = mocker.patch.dict(sys.modules, {"bpy": bpy, "mathutils": mathutils})
    frame_measure_class = mocker.patch(f"{BILLBOARD_BAKER}.BillboardFrameMeasure")
    mesher_class = mocker.patch(f"{BILLBOARD_BAKER}.BillboardMesher")
    create_composer = mocker.patch(f"{BILLBOARD_BAKER}.create_atlas_composer")
    baker_class = mocker.patch(f"{BILLBOARD_BAKER}.BillboardBaker")
    mesh_builder = mocker.MagicMock()

    assert baker_class.return_value == create_billboard_baker(mesh_builder)

    arguments = baker_class.call_args.args
    assert (
        frame_measure_class.return_value,
        mesher_class.return_value,
        mesh_builder,
        create_pass_materials,
        tempfile.TemporaryDirectory,
    ) == (arguments[0], arguments[1], arguments[2], arguments[3], arguments[6])
    assert (BakeScene, (modules["bpy"], modules["mathutils"].Vector)) == (arguments[4].func, arguments[4].args)
    assert (PassRenderer, (create_composer.return_value,)) == (arguments[5].func, arguments[5].args)
