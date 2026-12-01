from collections.abc import Sequence
from typing import Any

from treegen.blender.material_library import MaterialLibrary, create_material_library
from treegen.constants import UV_LAYER_NAME, WIND_COLOUR_ATTRIBUTE
from treegen.services.meshing.mesh_data import MeshPart
from treegen.services.meshing.mesh_merger import MeshMerger


class MeshBuilder:
    def __init__(self, bpy: Any, materials: MaterialLibrary, merger: MeshMerger) -> None:
        self._bpy = bpy
        self._materials = materials
        self._merger = merger

    def build(self, name: str, collection: Any, parts: Sequence[tuple[MeshPart, str]]) -> Any:
        merged = self._merger.merge([part for part, _ in parts])
        mesh = self._bpy.data.meshes.new(name)
        mesh.from_pydata(merged.positions, [], merged.triangles)
        for _, slot in parts:
            mesh.materials.append(self._materials.slot(slot))
        mesh.polygons.foreach_set("material_index", merged.triangle_parts)
        self._set_uvs(mesh, merged.uvs)
        self._set_wind_weights(mesh, merged.wind_weights)
        mesh.shade_smooth()
        mesh.normals_split_custom_set_from_vertices(merged.normals)
        mesh_object = self._bpy.data.objects.new(name, mesh)
        collection.objects.link(mesh_object)
        return mesh_object

    @staticmethod
    def _set_wind_weights(mesh: Any, wind_weights: Sequence[float]) -> None:
        colours = mesh.color_attributes.new(name=WIND_COLOUR_ATTRIBUTE, type="BYTE_COLOR", domain="POINT")
        colours.data.foreach_set("color", [value for weight in wind_weights for value in (weight, weight, weight, 1.0)])
        mesh.color_attributes.active_color = colours
        mesh.color_attributes.render_color_index = mesh.color_attributes.active_color_index

    @staticmethod
    def _set_uvs(mesh: Any, uvs: Sequence[Sequence[float]]) -> None:
        loop_vertices = [0] * len(mesh.loops)
        mesh.loops.foreach_get("vertex_index", loop_vertices)
        uv_layer = mesh.uv_layers.new(name=UV_LAYER_NAME)
        uv_layer.data.foreach_set("uv", [value for vertex in loop_vertices for value in uvs[vertex]])


def create_mesh_builder() -> MeshBuilder:
    import bpy

    return MeshBuilder(bpy, create_material_library(), MeshMerger())
