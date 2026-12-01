import sys
from collections.abc import Callable
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import pytest_mock

from tests.constants import ADAPTER_COLOUR_SPACE, ADAPTER_RENDER_METHOD, ADAPTER_TEXTURE_PATH
from treegen.blender.textured_materials import TexturedMaterials, create_textured_materials
from treegen.constants import DATA_COLOUR_SPACE, VIEW_ALPHA_CLIP_RENDER_METHOD, VIEW_GREEN_CHANNEL

TEXTURED_MATERIALS = "treegen.blender.textured_materials.TexturedMaterials"


@pytest.fixture
def material(mocker: pytest_mock.MockerFixture) -> MagicMock:
    textured = mocker.MagicMock()
    textured.surface_render_method = ADAPTER_RENDER_METHOD
    return textured


@pytest.fixture
def shader(material: MagicMock, shader_node: Callable[..., MagicMock]) -> MagicMock:
    principled = shader_node(inputs=["Base Color", "Normal", "Roughness", "Alpha"], outputs=["BSDF"])
    material.node_tree.nodes.new.side_effect = [principled, shader_node(inputs=["Surface"])]
    return principled


@pytest.fixture
def colour_path(tmp_path: Path) -> Path:
    return tmp_path / ADAPTER_TEXTURE_PATH


@pytest.fixture
def colour_node(shader_node: Callable[..., MagicMock]) -> MagicMock:
    return shader_node(outputs=["Color", "Alpha"])


def test_apply_feeds_a_colour_map_into_the_base_colour(
    bpy: MagicMock,
    material: MagicMock,
    shader: MagicMock,
    colour_path: Path,
    colour_node: MagicMock,
    mocker: pytest_mock.MockerFixture,
) -> None:
    image_node = mocker.patch(f"{TEXTURED_MATERIALS}._image_node", return_value=colour_node)
    opengl_normal = mocker.patch(f"{TEXTURED_MATERIALS}._opengl_normal")
    tree = material.node_tree

    assert material == TexturedMaterials(bpy).apply(material, colour_path)

    tree.nodes.clear.assert_called_once()
    assert [mocker.call("ShaderNodeBsdfPrincipled"), mocker.call("ShaderNodeOutputMaterial")] == (
        tree.nodes.new.call_args_list
    )
    image_node.assert_called_once_with(tree, colour_path, False)
    opengl_normal.assert_not_called()
    assert [
        mocker.call(shader.outputs["BSDF"], mocker.ANY),
        mocker.call(colour_node.outputs["Color"], shader.inputs["Base Color"]),
    ] == tree.links.new.call_args_list
    assert material.use_backface_culling is False
    assert ADAPTER_RENDER_METHOD == material.surface_render_method


def test_apply_links_the_shader_to_the_output(
    bpy: MagicMock,
    material: MagicMock,
    shader: MagicMock,
    colour_path: Path,
    colour_node: MagicMock,
    shader_node: Callable[..., MagicMock],
    mocker: pytest_mock.MockerFixture,
) -> None:
    output = shader_node(inputs=["Surface"])
    material.node_tree.nodes.new.side_effect = [shader, output]
    image_node = mocker.patch(f"{TEXTURED_MATERIALS}._image_node", return_value=colour_node)

    TexturedMaterials(bpy).apply(material, colour_path)

    image_node.assert_called_once()
    assert (
        mocker.call(shader.outputs["BSDF"], output.inputs["Surface"]) == material.node_tree.links.new.call_args_list[0]
    )


@pytest.mark.usefixtures("shader")
def test_apply_leaves_use_nodes_alone(
    bpy: MagicMock,
    material: MagicMock,
    colour_path: Path,
    colour_node: MagicMock,
    mocker: pytest_mock.MockerFixture,
) -> None:
    image_node = mocker.patch(f"{TEXTURED_MATERIALS}._image_node", return_value=colour_node)

    TexturedMaterials(bpy).apply(material, colour_path, alpha=True)

    image_node.assert_called_once()
    assert "use_nodes" not in vars(material)


def test_apply_links_the_normal_map(
    bpy: MagicMock,
    material: MagicMock,
    shader: MagicMock,
    colour_path: Path,
    colour_node: MagicMock,
    shader_node: Callable[..., MagicMock],
    tmp_path: Path,
    mocker: pytest_mock.MockerFixture,
) -> None:
    image_node = mocker.patch(f"{TEXTURED_MATERIALS}._image_node", return_value=colour_node)
    normal_map = shader_node(outputs=["Normal"])
    opengl_normal = mocker.patch(f"{TEXTURED_MATERIALS}._opengl_normal", return_value=normal_map)
    normal_path = tmp_path / "normal.png"

    TexturedMaterials(bpy).apply(material, colour_path, normal_path)

    image_node.assert_called_once_with(material.node_tree, colour_path, False)
    opengl_normal.assert_called_once_with(material.node_tree, normal_path)
    assert (
        mocker.call(normal_map.outputs["Normal"], shader.inputs["Normal"])
        == (material.node_tree.links.new.call_args_list[-1])
    )


def test_apply_links_the_roughness_map(
    bpy: MagicMock,
    material: MagicMock,
    shader: MagicMock,
    colour_path: Path,
    colour_node: MagicMock,
    shader_node: Callable[..., MagicMock],
    tmp_path: Path,
    mocker: pytest_mock.MockerFixture,
) -> None:
    roughness_node = shader_node(outputs=["Color"])
    image_node = mocker.patch(f"{TEXTURED_MATERIALS}._image_node", side_effect=[colour_node, roughness_node])
    roughness_path = tmp_path / "roughness.png"

    TexturedMaterials(bpy).apply(material, colour_path, None, roughness_path)

    tree = material.node_tree
    assert [mocker.call(tree, colour_path, False), mocker.call(tree, roughness_path, True)] == (
        image_node.call_args_list
    )
    assert (
        mocker.call(roughness_node.outputs["Color"], shader.inputs["Roughness"]) == (tree.links.new.call_args_list[-1])
    )


def test_apply_links_alpha_and_clips(
    bpy: MagicMock,
    material: MagicMock,
    shader: MagicMock,
    colour_path: Path,
    colour_node: MagicMock,
    mocker: pytest_mock.MockerFixture,
) -> None:
    image_node = mocker.patch(f"{TEXTURED_MATERIALS}._image_node", return_value=colour_node)

    TexturedMaterials(bpy).apply(material, colour_path, alpha=True)

    image_node.assert_called_once()
    assert (
        mocker.call(colour_node.outputs["Alpha"], shader.inputs["Alpha"])
        == (material.node_tree.links.new.call_args_list[-1])
    )
    assert VIEW_ALPHA_CLIP_RENDER_METHOD == material.surface_render_method


@pytest.mark.parametrize(("data", "expected_space"), [(True, DATA_COLOUR_SPACE), (False, ADAPTER_COLOUR_SPACE)])
def test_image_node(
    data: bool,
    expected_space: str,
    bpy: MagicMock,
    colour_path: Path,
    mocker: pytest_mock.MockerFixture,
) -> None:
    tree = mocker.MagicMock()
    image = bpy.data.images.load.return_value
    image.colorspace_settings.name = ADAPTER_COLOUR_SPACE
    node = tree.nodes.new.return_value

    assert node == TexturedMaterials(bpy)._image_node(tree, colour_path, data)

    tree.nodes.new.assert_called_once_with("ShaderNodeTexImage")
    bpy.data.images.load.assert_called_once_with(str(colour_path), check_existing=True)
    assert image == node.image
    assert expected_space == image.colorspace_settings.name


def test_opengl_normal(
    bpy: MagicMock,
    colour_path: Path,
    shader_node: Callable[..., MagicMock],
    mocker: pytest_mock.MockerFixture,
) -> None:
    image = shader_node(outputs=["Color"])
    image_node = mocker.patch(f"{TEXTURED_MATERIALS}._image_node", return_value=image)
    separate = shader_node(inputs=["Color"], outputs=["Red", VIEW_GREEN_CHANNEL, "Blue"])
    flip = shader_node(inputs=[0, 1], outputs=["Value"])
    combine = shader_node(inputs=["Red", VIEW_GREEN_CHANNEL, "Blue"], outputs=["Color"])
    normal_map = shader_node(inputs=["Color"])
    tree = mocker.MagicMock()
    tree.nodes.new.side_effect = [separate, flip, combine, normal_map]

    assert normal_map == TexturedMaterials(bpy)._opengl_normal(tree, colour_path)

    image_node.assert_called_once_with(tree, colour_path, True)
    assert [
        mocker.call("ShaderNodeSeparateColor"),
        mocker.call("ShaderNodeMath"),
        mocker.call("ShaderNodeCombineColor"),
        mocker.call("ShaderNodeNormalMap"),
    ] == tree.nodes.new.call_args_list
    assert ("SUBTRACT", 1.0) == (flip.operation, flip.inputs[0].default_value)
    assert [
        mocker.call(image.outputs["Color"], separate.inputs["Color"]),
        mocker.call(separate.outputs["Red"], combine.inputs["Red"]),
        mocker.call(separate.outputs["Blue"], combine.inputs["Blue"]),
        mocker.call(separate.outputs[VIEW_GREEN_CHANNEL], flip.inputs[1]),
        mocker.call(flip.outputs["Value"], combine.inputs[VIEW_GREEN_CHANNEL]),
        mocker.call(combine.outputs["Color"], normal_map.inputs["Color"]),
    ] == tree.links.new.call_args_list


def test_create_textured_materials(bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    modules = mocker.patch.dict(sys.modules, {"bpy": bpy})
    materials_class = mocker.patch("treegen.blender.textured_materials.TexturedMaterials")

    assert materials_class.return_value == create_textured_materials()

    materials_class.assert_called_once_with(modules["bpy"])
