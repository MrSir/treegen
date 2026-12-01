from pathlib import Path
from typing import Any

from treegen.constants import DATA_COLOUR_SPACE, VIEW_ALPHA_CLIP_RENDER_METHOD, VIEW_GREEN_CHANNEL


class TexturedMaterials:
    def __init__(self, bpy: Any) -> None:
        self._bpy = bpy

    def apply(
        self,
        material: Any,
        colour_path: Path,
        normal_path: Path | None = None,
        roughness_path: Path | None = None,
        alpha: bool = False,
    ) -> Any:
        tree = material.node_tree
        tree.nodes.clear()
        shader = tree.nodes.new("ShaderNodeBsdfPrincipled")
        output = tree.nodes.new("ShaderNodeOutputMaterial")
        tree.links.new(shader.outputs["BSDF"], output.inputs["Surface"])
        colour = self._image_node(tree, colour_path, False)
        tree.links.new(colour.outputs["Color"], shader.inputs["Base Color"])
        if normal_path is not None:
            tree.links.new(self._opengl_normal(tree, normal_path).outputs["Normal"], shader.inputs["Normal"])
        if roughness_path is not None:
            tree.links.new(self._image_node(tree, roughness_path, True).outputs["Color"], shader.inputs["Roughness"])
        material.use_backface_culling = False
        if alpha:
            tree.links.new(colour.outputs["Alpha"], shader.inputs["Alpha"])
            material.surface_render_method = VIEW_ALPHA_CLIP_RENDER_METHOD
        return material

    def _image_node(self, tree: Any, path: Path, data: bool) -> Any:
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = self._bpy.data.images.load(str(path), check_existing=True)
        if data:
            node.image.colorspace_settings.name = DATA_COLOUR_SPACE
        return node

    def _opengl_normal(self, tree: Any, path: Path) -> Any:
        image = self._image_node(tree, path, True)
        separate = tree.nodes.new("ShaderNodeSeparateColor")
        flip = tree.nodes.new("ShaderNodeMath")
        flip.operation = "SUBTRACT"
        flip.inputs[0].default_value = 1.0
        combine = tree.nodes.new("ShaderNodeCombineColor")
        normal_map = tree.nodes.new("ShaderNodeNormalMap")
        tree.links.new(image.outputs["Color"], separate.inputs["Color"])
        for channel in ("Red", "Blue"):
            tree.links.new(separate.outputs[channel], combine.inputs[channel])
        tree.links.new(separate.outputs[VIEW_GREEN_CHANNEL], flip.inputs[1])
        tree.links.new(flip.outputs["Value"], combine.inputs[VIEW_GREEN_CHANNEL])
        tree.links.new(combine.outputs["Color"], normal_map.inputs["Color"])
        return normal_map


def create_textured_materials() -> TexturedMaterials:
    import bpy

    return TexturedMaterials(bpy)
