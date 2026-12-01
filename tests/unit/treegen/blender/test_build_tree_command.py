from pathlib import Path
from unittest.mock import MagicMock

import pytest
import pytest_mock

from tests.constants import ADAPTER_FBX_FILE_NAME, ADAPTER_MESH_NAME
from treegen.blender.build_tree_command import BuildTreeCommand, create_build_tree_command
from treegen.constants import BARK_SLOT, BILLBOARD_COLLECTION, CARDS_SLOT, LOD_COLLECTION_PREFIX

BUILD_TREE_COMMAND = "treegen.blender.build_tree_command"
COMMAND_PARTS = (
    "parameter_reader",
    "generator",
    "blend_file",
    "curves",
    "seed_store",
    "collections",
    "mesh_builder",
    "baker",
    "exporter",
    "view_file",
)


@pytest.fixture
def parts(mocker: pytest_mock.MockerFixture) -> dict[str, MagicMock]:
    return {name: mocker.MagicMock() for name in COMMAND_PARTS}


@pytest.fixture
def command(parts: dict[str, MagicMock]) -> BuildTreeCommand:
    return BuildTreeCommand(**parts)


@pytest.fixture
def request_mock(mocker: pytest_mock.MockerFixture) -> MagicMock:
    return mocker.MagicMock()


def test_run(
    command: BuildTreeCommand,
    parts: dict[str, MagicMock],
    request_mock: MagicMock,
    capsys: pytest.CaptureFixture[str],
    mocker: pytest_mock.MockerFixture,
) -> None:
    generation = mocker.MagicMock()
    generation.lods = [mocker.MagicMock(), mocker.MagicMock()]
    generation_method = mocker.patch(f"{BUILD_TREE_COMMAND}.BuildTreeCommand._generation", return_value=generation)
    lod_objects = [mocker.MagicMock(), mocker.MagicMock()]
    lod_object = mocker.patch(f"{BUILD_TREE_COMMAND}.BuildTreeCommand._lod_object", side_effect=lod_objects)
    report = mocker.patch(f"{BUILD_TREE_COMMAND}.BuildTreeCommand._report")
    parameters = parts["parameter_reader"].read_file.return_value
    billboard = parts["baker"].bake.return_value
    exported = parts["exporter"].export.return_value

    command.run(request_mock)

    parts["parameter_reader"].read_file.assert_called_once_with(request_mock.folder.parameters_path)
    generation_method.assert_called_once_with(request_mock, parameters)
    assert [mocker.call(request_mock.folder, lod) for lod in generation.lods] == lod_object.call_args_list
    parts["collections"].fresh.assert_called_once_with(BILLBOARD_COLLECTION)
    parts["baker"].bake.assert_called_once_with(
        lod_objects[0],
        generation.lods[0],
        generation.skeleton.nodes[0].position,
        request_mock.folder,
        parts["collections"].fresh.return_value,
    )
    exported_objects = [*lod_objects, billboard]
    assert [mocker.call(mesh_object.name) for mesh_object in exported_objects] == (
        request_mock.folder.mesh_export_path.call_args_list
    )
    assert [
        mocker.call(mesh_object, request_mock.folder.mesh_export_path.return_value) for mesh_object in exported_objects
    ] == parts["exporter"].export.call_args_list
    assert [mocker.call(mesh_object, exported) for mesh_object in exported_objects] == report.call_args_list
    parts["view_file"].save.assert_called_once_with(request_mock.folder, lod_objects)
    assert f"treegen: LOD view -> {parts['view_file'].save.return_value}\n" == capsys.readouterr().out


def test_generation_from_blend(
    command: BuildTreeCommand,
    parts: dict[str, MagicMock],
    request_mock: MagicMock,
    mocker: pytest_mock.MockerFixture,
) -> None:
    request_mock.from_blend = True
    parameters = mocker.MagicMock()

    assert parts["generator"].generate.return_value == command._generation(request_mock, parameters)

    parts["blend_file"].open.assert_called_once_with(request_mock.folder.blend_path)
    parts["generator"].generate.assert_called_once_with(
        parameters,
        parts["seed_store"].load.return_value,
        parts["curves"].read.return_value,
    )
    parts["blend_file"].reset.assert_not_called()
    parts["blend_file"].save.assert_not_called()
    parts["curves"].write.assert_not_called()
    parts["seed_store"].save.assert_not_called()


def test_generation_from_seed(
    command: BuildTreeCommand,
    parts: dict[str, MagicMock],
    request_mock: MagicMock,
    mocker: pytest_mock.MockerFixture,
) -> None:
    request_mock.from_blend = False
    parameters = mocker.MagicMock()
    generation = parts["generator"].generate.return_value

    assert generation == command._generation(request_mock, parameters)

    parts["blend_file"].reset.assert_called_once()
    parts["generator"].generate.assert_called_once_with(parameters, request_mock.seed)
    parts["curves"].write.assert_called_once_with(generation.skeleton)
    parts["seed_store"].save.assert_called_once_with(request_mock.seed)
    parts["blend_file"].save.assert_called_once_with(request_mock.folder.blend_path)
    parts["blend_file"].open.assert_not_called()
    parts["curves"].read.assert_not_called()


def test_lod_object(command: BuildTreeCommand, parts: dict[str, MagicMock], mocker: pytest_mock.MockerFixture) -> None:
    folder = mocker.MagicMock()
    lod = mocker.MagicMock(lod=2)
    mesh_builder = parts["mesh_builder"]

    assert mesh_builder.build.return_value == command._lod_object(folder, lod)

    folder.lod_asset_name.assert_called_once_with(2)
    parts["collections"].fresh.assert_called_once_with(f"{LOD_COLLECTION_PREFIX}2")
    mesh_builder.build.assert_called_once_with(
        folder.lod_asset_name.return_value,
        parts["collections"].fresh.return_value,
        [(lod.bark, BARK_SLOT), (lod.cards, CARDS_SLOT)],
    )


def test_report(tmp_path: Path, capsys: pytest.CaptureFixture[str], mocker: pytest_mock.MockerFixture) -> None:
    path = tmp_path / ADAPTER_FBX_FILE_NAME
    path.write_bytes(b"12345")
    mesh_object = mocker.MagicMock()
    mesh_object.name = ADAPTER_MESH_NAME
    mesh_object.data.polygons = [object(), object(), object()]

    BuildTreeCommand._report(mesh_object, path)

    assert f"treegen: {ADAPTER_MESH_NAME} 3 triangles -> {path} (5 bytes)\n" == capsys.readouterr().out


def test_create_build_tree_command(mocker: pytest_mock.MockerFixture) -> None:
    factories = {
        name: mocker.patch(f"{BUILD_TREE_COMMAND}.{name}")
        for name in (
            "SpeciesParameterReader",
            "create_tree_generator",
            "create_blend_file",
            "create_skeleton_curves",
            "create_seed_store",
            "create_scene_collections",
            "create_mesh_builder",
            "create_billboard_baker",
            "create_fbx_exporter",
            "create_lod_view_file",
        )
    }
    command_class = mocker.patch(f"{BUILD_TREE_COMMAND}.BuildTreeCommand")
    mesh_builder = factories["create_mesh_builder"].return_value

    assert command_class.return_value == create_build_tree_command()

    factories["create_billboard_baker"].assert_called_once_with(mesh_builder)
    command_class.assert_called_once_with(
        parameter_reader=factories["SpeciesParameterReader"].return_value,
        generator=factories["create_tree_generator"].return_value,
        blend_file=factories["create_blend_file"].return_value,
        curves=factories["create_skeleton_curves"].return_value,
        seed_store=factories["create_seed_store"].return_value,
        collections=factories["create_scene_collections"].return_value,
        mesh_builder=mesh_builder,
        baker=factories["create_billboard_baker"].return_value,
        exporter=factories["create_fbx_exporter"].return_value,
        view_file=factories["create_lod_view_file"].return_value,
    )
