import sys
from unittest.mock import MagicMock

import pytest
import pytest_mock

from tests.constants import ADAPTER_MESH_NAME
from treegen.blender.mesh_builder import MeshBuilder, create_mesh_builder
from treegen.constants import BARK_SLOT, CARDS_SLOT, UV_LAYER_NAME, WIND_COLOUR_ATTRIBUTE

MESH_BUILDER = "treegen.blender.mesh_builder"


@pytest.fixture
def materials(mocker: pytest_mock.MockerFixture) -> MagicMock:
    return mocker.MagicMock()


@pytest.fixture
def merger(mocker: pytest_mock.MockerFixture) -> MagicMock:
    return mocker.MagicMock()


def test_build(bpy: MagicMock, materials: MagicMock, merger: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    set_uvs = mocker.patch(f"{MESH_BUILDER}.MeshBuilder._set_uvs")
    set_wind_weights = mocker.patch(f"{MESH_BUILDER}.MeshBuilder._set_wind_weights")
    bark = mocker.MagicMock()
    cards = mocker.MagicMock()
    collection = mocker.MagicMock()
    merged = merger.merge.return_value
    mesh = bpy.data.meshes.new.return_value
    mesh_object = bpy.data.objects.new.return_value

    built = MeshBuilder(bpy, materials, merger).build(
        ADAPTER_MESH_NAME, collection, [(bark, BARK_SLOT), (cards, CARDS_SLOT)]
    )

    assert mesh_object == built
    merger.merge.assert_called_once_with([bark, cards])
    bpy.data.meshes.new.assert_called_once_with(ADAPTER_MESH_NAME)
    mesh.from_pydata.assert_called_once_with(merged.positions, [], merged.triangles)
    assert [mocker.call(BARK_SLOT), mocker.call(CARDS_SLOT)] == materials.slot.call_args_list
    assert [mocker.call(materials.slot.return_value)] * 2 == mesh.materials.append.call_args_list
    mesh.polygons.foreach_set.assert_called_once_with("material_index", merged.triangle_parts)
    set_uvs.assert_called_once_with(mesh, merged.uvs)
    set_wind_weights.assert_called_once_with(mesh, merged.wind_weights)
    mesh.shade_smooth.assert_called_once()
    mesh.normals_split_custom_set_from_vertices.assert_called_once_with(merged.normals)
    bpy.data.objects.new.assert_called_once_with(ADAPTER_MESH_NAME, mesh)
    collection.objects.link.assert_called_once_with(mesh_object)


def test_set_wind_weights(mocker: pytest_mock.MockerFixture) -> None:
    mesh = mocker.MagicMock()
    colours = mesh.color_attributes.new.return_value

    MeshBuilder._set_wind_weights(mesh, [0.0, 0.5])

    mesh.color_attributes.new.assert_called_once_with(name=WIND_COLOUR_ATTRIBUTE, type="BYTE_COLOR", domain="POINT")
    colours.data.foreach_set.assert_called_once_with("color", [0.0, 0.0, 0.0, 1.0, 0.5, 0.5, 0.5, 1.0])
    assert colours == mesh.color_attributes.active_color
    assert mesh.color_attributes.active_color_index == mesh.color_attributes.render_color_index


def test_set_uvs(mocker: pytest_mock.MockerFixture) -> None:
    mesh = mocker.MagicMock()
    mesh.loops.__len__.return_value = 3
    mesh.loops.foreach_get.side_effect = lambda _name, target: target.__setitem__(slice(None), [1, 0, 1])
    uv_layer = mesh.uv_layers.new.return_value

    MeshBuilder._set_uvs(mesh, [(0.0, 0.1), (0.2, 0.3)])

    mesh.loops.foreach_get.assert_called_once_with("vertex_index", [1, 0, 1])
    mesh.uv_layers.new.assert_called_once_with(name=UV_LAYER_NAME)
    uv_layer.data.foreach_set.assert_called_once_with("uv", [0.2, 0.3, 0.0, 0.1, 0.2, 0.3])


def test_create_mesh_builder(bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    modules = mocker.patch.dict(sys.modules, {"bpy": bpy})
    create_library = mocker.patch(f"{MESH_BUILDER}.create_material_library")
    merger_class = mocker.patch(f"{MESH_BUILDER}.MeshMerger")
    builder_class = mocker.patch(f"{MESH_BUILDER}.MeshBuilder")

    assert builder_class.return_value == create_mesh_builder()

    builder_class.assert_called_once_with(modules["bpy"], create_library.return_value, merger_class.return_value)
