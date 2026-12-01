import sys
from collections.abc import Callable
from unittest.mock import MagicMock

import pytest
import pytest_mock

from tests.constants import ADAPTER_MATERIAL_NAME
from treegen.blender.pass_materials import PassMaterials, ShaderGraph, create_pass_materials
from treegen.constants import (
    BARK_SLOT,
    CARDS_SLOT,
    COLOUR_MAP_SUFFIX,
    NORMAL_ENCODE_OFFSET,
    NORMAL_ENCODE_SCALE,
    SLOT_PREVIEW_COLOURS,
)
from treegen.services.species.species_folder import SpeciesFolder

PASS_MATERIALS = "treegen.blender.pass_materials"


@pytest.fixture
def graph(bpy: MagicMock, shader_node: Callable[..., MagicMock]) -> ShaderGraph:
    shader_graph = ShaderGraph(bpy, ADAPTER_MATERIAL_NAME)
    shader_graph.output = shader_node(inputs=["Surface"])
    bpy.reset_mock()
    return shader_graph


@pytest.fixture
def graph_factory(mocker: pytest_mock.MockerFixture) -> MagicMock:
    return mocker.MagicMock()


@pytest.fixture
def pass_materials(bpy: MagicMock, graph_factory: MagicMock, species_folder: SpeciesFolder) -> PassMaterials:
    return PassMaterials(bpy, graph_factory, species_folder)


@pytest.fixture
def graph_mock(mocker: pytest_mock.MockerFixture) -> MagicMock:
    return mocker.MagicMock()


def test_shader_graph_init(bpy: MagicMock) -> None:
    material = bpy.data.materials.new.return_value
    nodes = material.node_tree.nodes

    graph = ShaderGraph(bpy, ADAPTER_MATERIAL_NAME)

    bpy.data.materials.new.assert_called_once_with(ADAPTER_MATERIAL_NAME)
    assert (material, nodes, material.node_tree.links) == (graph.material, graph.nodes, graph.links)
    nodes.clear.assert_called_once()
    nodes.new.assert_called_once_with("ShaderNodeOutputMaterial")
    assert nodes.new.return_value == graph.output


def test_shader_graph_node(graph: ShaderGraph) -> None:
    node = graph.node("ShaderNodeVectorMath", operation="MULTIPLY", label="scale")

    assert graph.nodes.new.return_value == node
    graph.nodes.new.assert_called_once_with("ShaderNodeVectorMath")
    assert ("MULTIPLY", "scale") == (node.operation, node.label)


def test_shader_graph_link(graph: ShaderGraph, mocker: pytest_mock.MockerFixture) -> None:
    source = mocker.MagicMock()
    target = mocker.MagicMock()

    graph.link(source, target)

    graph.links.new.assert_called_once_with(source, target)


def test_shader_graph_emit_without_alpha(
    graph: ShaderGraph,
    shader_node: Callable[..., MagicMock],
    mocker: pytest_mock.MockerFixture,
) -> None:
    emission = shader_node(inputs=["Color"], outputs=["Emission"])
    node = mocker.patch(f"{PASS_MATERIALS}.ShaderGraph.node", return_value=emission)
    link = mocker.patch(f"{PASS_MATERIALS}.ShaderGraph.link")
    colour = mocker.MagicMock()

    assert graph.material == graph.emit(colour, None)

    node.assert_called_once_with("ShaderNodeEmission")
    assert [
        mocker.call(colour, emission.inputs["Color"]),
        mocker.call(emission.outputs["Emission"], graph.output.inputs["Surface"]),
    ] == link.call_args_list


def test_shader_graph_emit_with_alpha(
    graph: ShaderGraph,
    shader_node: Callable[..., MagicMock],
    mocker: pytest_mock.MockerFixture,
) -> None:
    emission = shader_node(inputs=["Color"], outputs=["Emission"])
    mix = shader_node(inputs=["Fac", 1, 2], outputs=["Shader"])
    transparent = shader_node(outputs=["BSDF"])
    node = mocker.patch(f"{PASS_MATERIALS}.ShaderGraph.node", side_effect=[emission, mix, transparent])
    link = mocker.patch(f"{PASS_MATERIALS}.ShaderGraph.link")
    colour = mocker.MagicMock()
    alpha = mocker.MagicMock()

    assert graph.material == graph.emit(colour, alpha)

    assert [
        mocker.call("ShaderNodeEmission"),
        mocker.call("ShaderNodeMixShader"),
        mocker.call("ShaderNodeBsdfTransparent"),
    ] == node.call_args_list
    assert [
        mocker.call(colour, emission.inputs["Color"]),
        mocker.call(alpha, mix.inputs["Fac"]),
        mocker.call(transparent.outputs["BSDF"], mix.inputs[1]),
        mocker.call(emission.outputs["Emission"], mix.inputs[2]),
        mocker.call(mix.outputs["Shader"], graph.output.inputs["Surface"]),
    ] == link.call_args_list


def test_colour(pass_materials: PassMaterials, mocker: pytest_mock.MockerFixture) -> None:
    colour_material = mocker.patch(f"{PASS_MATERIALS}.PassMaterials._colour_material", side_effect=["bark", "cards"])

    assert {BARK_SLOT: "bark", CARDS_SLOT: "cards"} == pass_materials.colour()

    assert [mocker.call(BARK_SLOT), mocker.call(CARDS_SLOT)] == colour_material.call_args_list


def test_normal(pass_materials: PassMaterials, mocker: pytest_mock.MockerFixture) -> None:
    normal_material = mocker.patch(f"{PASS_MATERIALS}.PassMaterials._normal_material", side_effect=["bark", "cards"])

    assert {BARK_SLOT: "bark", CARDS_SLOT: "cards"} == pass_materials.normal()

    assert [mocker.call(BARK_SLOT), mocker.call(CARDS_SLOT)] == normal_material.call_args_list


def test_remove(
    pass_materials: PassMaterials,
    bpy: MagicMock,
    graph_factory: MagicMock,
    mocker: pytest_mock.MockerFixture,
) -> None:
    graphs = [mocker.MagicMock(), mocker.MagicMock()]
    graph_factory.side_effect = graphs
    pass_materials._graph("first")
    pass_materials._graph("second")

    pass_materials.remove()
    pass_materials.remove()

    assert [mocker.call([graph.material for graph in graphs]), mocker.call([])] == bpy.data.batch_remove.call_args_list


def test_graph(pass_materials: PassMaterials, graph_factory: MagicMock) -> None:
    graph = graph_factory.return_value

    assert graph == pass_materials._graph(ADAPTER_MATERIAL_NAME)

    graph_factory.assert_called_once_with(ADAPTER_MATERIAL_NAME)
    assert [graph.material] == pass_materials._created


def test_colour_material_with_texture(
    pass_materials: PassMaterials,
    graph_mock: MagicMock,
    shader_node: Callable[..., MagicMock],
    mocker: pytest_mock.MockerFixture,
) -> None:
    graph = mocker.patch(f"{PASS_MATERIALS}.PassMaterials._graph", return_value=graph_mock)
    texture = mocker.patch(
        f"{PASS_MATERIALS}.PassMaterials._texture",
        return_value=shader_node(outputs=["Color", "Alpha"]),
    )

    assert graph_mock.emit.return_value == pass_materials._colour_material(CARDS_SLOT)

    graph.assert_called_once_with(f"TreeGenColourPass_{CARDS_SLOT}")
    texture.assert_called_once_with(graph_mock, CARDS_SLOT)
    graph_mock.emit.assert_called_once_with(
        texture.return_value.outputs["Color"],
        texture.return_value.outputs["Alpha"],
    )
    graph_mock.node.assert_not_called()


def test_colour_material_without_texture(
    pass_materials: PassMaterials,
    graph_mock: MagicMock,
    shader_node: Callable[..., MagicMock],
    mocker: pytest_mock.MockerFixture,
) -> None:
    graph = mocker.patch(f"{PASS_MATERIALS}.PassMaterials._graph", return_value=graph_mock)
    texture = mocker.patch(f"{PASS_MATERIALS}.PassMaterials._texture", return_value=None)
    colour = shader_node(outputs=["Color"])
    graph_mock.node.return_value = colour

    assert graph_mock.emit.return_value == pass_materials._colour_material(BARK_SLOT)

    graph.assert_called_once_with(f"TreeGenColourPass_{BARK_SLOT}")
    texture.assert_called_once_with(graph_mock, BARK_SLOT)
    graph_mock.node.assert_called_once_with("ShaderNodeRGB")
    assert SLOT_PREVIEW_COLOURS[BARK_SLOT] == colour.outputs["Color"].default_value
    graph_mock.emit.assert_called_once_with(colour.outputs["Color"], None)


def test_normal_material(
    pass_materials: PassMaterials,
    graph_mock: MagicMock,
    shader_node: Callable[..., MagicMock],
    mocker: pytest_mock.MockerFixture,
) -> None:
    graph = mocker.patch(f"{PASS_MATERIALS}.PassMaterials._graph", return_value=graph_mock)
    encode = mocker.patch(f"{PASS_MATERIALS}.PassMaterials._encode")
    texture = mocker.patch(f"{PASS_MATERIALS}.PassMaterials._texture", return_value=shader_node(outputs=["Alpha"]))
    geometry = shader_node(outputs=["Normal"])
    to_camera = shader_node(inputs=["Vector"], outputs=["Vector"])
    graph_mock.node.side_effect = [geometry, to_camera]

    assert graph_mock.emit.return_value == pass_materials._normal_material(BARK_SLOT)

    graph.assert_called_once_with(f"TreeGenNormalPass_{BARK_SLOT}")
    assert [
        mocker.call("ShaderNodeNewGeometry"),
        mocker.call("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="WORLD", convert_to="CAMERA"),
    ] == graph_mock.node.call_args_list
    graph_mock.link.assert_called_once_with(geometry.outputs["Normal"], to_camera.inputs["Vector"])
    encode.assert_called_once_with(graph_mock, to_camera.outputs["Vector"])
    texture.assert_called_once_with(graph_mock, BARK_SLOT)
    graph_mock.emit.assert_called_once_with(encode.return_value, texture.return_value.outputs["Alpha"])


def test_normal_material_without_texture(
    pass_materials: PassMaterials,
    graph_mock: MagicMock,
    mocker: pytest_mock.MockerFixture,
) -> None:
    graph = mocker.patch(f"{PASS_MATERIALS}.PassMaterials._graph", return_value=graph_mock)
    encode = mocker.patch(f"{PASS_MATERIALS}.PassMaterials._encode")
    texture = mocker.patch(f"{PASS_MATERIALS}.PassMaterials._texture", return_value=None)

    assert graph_mock.emit.return_value == pass_materials._normal_material(CARDS_SLOT)

    graph.assert_called_once_with(f"TreeGenNormalPass_{CARDS_SLOT}")
    texture.assert_called_once_with(graph_mock, CARDS_SLOT)
    graph_mock.emit.assert_called_once_with(encode.return_value, None)


def test_encode(
    graph_mock: MagicMock, shader_node: Callable[..., MagicMock], mocker: pytest_mock.MockerFixture
) -> None:
    scale = shader_node(inputs=[0, 1], outputs=["Vector"])
    offset = shader_node(inputs=[0, 1], outputs=["Vector"])
    graph_mock.node.side_effect = [scale, offset]
    vector = mocker.MagicMock()

    assert offset.outputs["Vector"] == PassMaterials._encode(graph_mock, vector)

    assert [
        mocker.call("ShaderNodeVectorMath", operation="MULTIPLY"),
        mocker.call("ShaderNodeVectorMath", operation="ADD"),
    ] == graph_mock.node.call_args_list
    assert (NORMAL_ENCODE_SCALE, NORMAL_ENCODE_OFFSET) == (
        scale.inputs[1].default_value,
        offset.inputs[1].default_value,
    )
    assert [
        mocker.call(vector, scale.inputs[0]),
        mocker.call(scale.outputs["Vector"], offset.inputs[0]),
    ] == graph_mock.link.call_args_list


def test_texture(
    pass_materials: PassMaterials,
    bpy: MagicMock,
    graph_mock: MagicMock,
    species_folder: SpeciesFolder,
) -> None:
    path = species_folder.source_texture_path(CARDS_SLOT, COLOUR_MAP_SUFFIX)
    path.parent.mkdir(parents=True)
    path.write_bytes(b"")

    assert graph_mock.node.return_value == pass_materials._texture(graph_mock, CARDS_SLOT)

    bpy.data.images.load.assert_called_once_with(str(path), check_existing=True)
    graph_mock.node.assert_called_once_with("ShaderNodeTexImage", image=bpy.data.images.load.return_value)


def test_texture_skips_a_missing_colour_map(
    pass_materials: PassMaterials,
    bpy: MagicMock,
    graph_mock: MagicMock,
) -> None:
    assert pass_materials._texture(graph_mock, CARDS_SLOT) is None

    bpy.data.images.load.assert_not_called()
    graph_mock.node.assert_not_called()


def test_create_pass_materials(
    bpy: MagicMock,
    species_folder: SpeciesFolder,
    mocker: pytest_mock.MockerFixture,
) -> None:
    modules = mocker.patch.dict(sys.modules, {"bpy": bpy})
    materials_class = mocker.patch(f"{PASS_MATERIALS}.PassMaterials")

    assert materials_class.return_value == create_pass_materials(species_folder)

    arguments = materials_class.call_args.args
    assert (modules["bpy"], species_folder) == (arguments[0], arguments[2])
    assert (ShaderGraph, (modules["bpy"],)) == (arguments[1].func, arguments[1].args)
