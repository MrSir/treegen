from collections.abc import Callable
from functools import partial
from typing import Any

from treegen.constants import (
    BARK_SLOT,
    CARDS_SLOT,
    COLOUR_MAP_SUFFIX,
    NORMAL_ENCODE_OFFSET,
    NORMAL_ENCODE_SCALE,
    SLOT_PREVIEW_COLOURS,
)
from treegen.services.species.species_folder import SpeciesFolder


class ShaderGraph:
    def __init__(self, bpy: Any, name: str) -> None:
        self.material = bpy.data.materials.new(name)
        self.nodes = self.material.node_tree.nodes
        self.links = self.material.node_tree.links
        self.nodes.clear()
        self.output = self.nodes.new("ShaderNodeOutputMaterial")

    def node(self, node_type: str, **properties: Any) -> Any:
        node = self.nodes.new(node_type)
        for key, value in properties.items():
            setattr(node, key, value)
        return node

    def link(self, source: Any, target: Any) -> None:
        self.links.new(source, target)

    def emit(self, colour: Any, alpha: Any) -> Any:
        emission = self.node("ShaderNodeEmission")
        self.link(colour, emission.inputs["Color"])
        if alpha is None:
            self.link(emission.outputs["Emission"], self.output.inputs["Surface"])
            return self.material
        mix = self.node("ShaderNodeMixShader")
        self.link(alpha, mix.inputs["Fac"])
        self.link(self.node("ShaderNodeBsdfTransparent").outputs["BSDF"], mix.inputs[1])
        self.link(emission.outputs["Emission"], mix.inputs[2])
        self.link(mix.outputs["Shader"], self.output.inputs["Surface"])
        return self.material


class PassMaterials:
    def __init__(self, bpy: Any, graph_factory: Callable[[str], ShaderGraph], folder: SpeciesFolder) -> None:
        self._bpy = bpy
        self._graph_factory = graph_factory
        self._folder = folder
        self._created: list[Any] = []

    def colour(self) -> dict[str, Any]:
        return {slot: self._colour_material(slot) for slot in (BARK_SLOT, CARDS_SLOT)}

    def normal(self) -> dict[str, Any]:
        return {slot: self._normal_material(slot) for slot in (BARK_SLOT, CARDS_SLOT)}

    def remove(self) -> None:
        self._bpy.data.batch_remove(self._created)
        self._created = []

    def _graph(self, name: str) -> ShaderGraph:
        graph = self._graph_factory(name)
        self._created.append(graph.material)
        return graph

    def _colour_material(self, slot: str) -> Any:
        graph = self._graph(f"TreeGenColourPass_{slot}")
        texture = self._texture(graph, slot)
        if texture is None:
            colour = graph.node("ShaderNodeRGB")
            colour.outputs["Color"].default_value = SLOT_PREVIEW_COLOURS[slot]
            return graph.emit(colour.outputs["Color"], None)
        return graph.emit(texture.outputs["Color"], texture.outputs["Alpha"])

    def _normal_material(self, slot: str) -> Any:
        graph = self._graph(f"TreeGenNormalPass_{slot}")
        geometry = graph.node("ShaderNodeNewGeometry")
        to_camera = graph.node(
            "ShaderNodeVectorTransform",
            vector_type="NORMAL",
            convert_from="WORLD",
            convert_to="CAMERA",
        )
        graph.link(geometry.outputs["Normal"], to_camera.inputs["Vector"])
        encoded = self._encode(graph, to_camera.outputs["Vector"])
        texture = self._texture(graph, slot)
        return graph.emit(encoded, None if texture is None else texture.outputs["Alpha"])

    @staticmethod
    def _encode(graph: ShaderGraph, vector: Any) -> Any:
        scale = graph.node("ShaderNodeVectorMath", operation="MULTIPLY")
        scale.inputs[1].default_value = NORMAL_ENCODE_SCALE
        graph.link(vector, scale.inputs[0])
        offset = graph.node("ShaderNodeVectorMath", operation="ADD")
        offset.inputs[1].default_value = NORMAL_ENCODE_OFFSET
        graph.link(scale.outputs["Vector"], offset.inputs[0])
        return offset.outputs["Vector"]

    def _texture(self, graph: ShaderGraph, slot: str) -> Any:
        path = self._folder.source_texture_path(slot, COLOUR_MAP_SUFFIX)
        if not path.is_file():
            return None
        return graph.node("ShaderNodeTexImage", image=self._bpy.data.images.load(str(path), check_existing=True))


def create_pass_materials(folder: SpeciesFolder) -> PassMaterials:
    import bpy

    return PassMaterials(bpy, partial(ShaderGraph, bpy), folder)
