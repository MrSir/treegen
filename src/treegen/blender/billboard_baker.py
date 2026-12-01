import tempfile
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, ExitStack, contextmanager
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Any

from treegen.blender.atlas_composer import AtlasComposer, create_atlas_composer
from treegen.blender.bake_scene import BakeScene
from treegen.blender.mesh_builder import MeshBuilder
from treegen.blender.pass_materials import PassMaterials, create_pass_materials
from treegen.constants import (
    BILLBOARD_SLOT,
    BILLBOARD_VIEW_DIRECTIONS,
    COLOUR_MAP_SUFFIX,
    COLOUR_VIEW_TRANSFORM,
    DATA_VIEW_TRANSFORM,
    NORMAL_MAP_SUFFIX,
    PNG_FILE_EXTENSION,
)
from treegen.services.geometry.vector_math import Vector3
from treegen.services.meshing.billboard_mesher import BillboardFrame, BillboardFrameMeasure, BillboardMesher
from treegen.services.meshing.mesh_data import TreeMeshData
from treegen.services.species.species_folder import SpeciesFolder


@dataclass(frozen=True)
class RenderPass:
    map_suffix: str
    film_transparent: bool
    view_transform: str
    materials: dict


@contextmanager
def swapped_materials(mesh: Any, replacements: dict[str, Any]) -> Iterator[None]:
    originals = list(mesh.materials)
    for index, material in enumerate(originals):
        mesh.materials[index] = replacements[material.name]
    try:
        yield
    finally:
        for index, material in enumerate(originals):
            mesh.materials[index] = material


class PassRenderer:
    def __init__(
        self,
        composer: AtlasComposer,
        scene: BakeScene,
        lod_object: Any,
        temporary_folder: Path,
        species_folder: SpeciesFolder,
    ) -> None:
        self._composer = composer
        self._scene = scene
        self._lod_object = lod_object
        self._temporary_folder = temporary_folder
        self._species_folder = species_folder

    def render(self, render_pass: RenderPass) -> Path:
        with swapped_materials(self._lod_object.data, render_pass.materials):
            views = [
                self._render_view(render_pass, index, direction)
                for index, direction in enumerate(BILLBOARD_VIEW_DIRECTIONS)
            ]
        return self._composer.compose(
            views,
            self._species_folder.billboard_texture_path(render_pass.map_suffix),
            render_pass.film_transparent,
        )

    def _render_view(self, render_pass: RenderPass, index: int, direction: Vector3) -> Path:
        path = self._temporary_folder / f"{render_pass.map_suffix}_{index}{PNG_FILE_EXTENSION}"
        return self._scene.render(direction, render_pass.film_transparent, render_pass.view_transform, path)


BakeSceneFactory = Callable[[Any, BillboardFrame], BakeScene]
PassRendererFactory = Callable[[BakeScene, Any, Path, SpeciesFolder], PassRenderer]
TemporaryDirectoryFactory = Callable[[], AbstractContextManager[str]]


class BillboardBaker:
    def __init__(
        self,
        frame_measure: BillboardFrameMeasure,
        mesher: BillboardMesher,
        mesh_builder: MeshBuilder,
        pass_materials_factory: Callable[[SpeciesFolder], PassMaterials],
        scene_factory: BakeSceneFactory,
        renderer_factory: PassRendererFactory,
        temporary_directory: TemporaryDirectoryFactory,
    ) -> None:
        self._frame_measure = frame_measure
        self._mesher = mesher
        self._mesh_builder = mesh_builder
        self._pass_materials_factory = pass_materials_factory
        self._scene_factory = scene_factory
        self._renderer_factory = renderer_factory
        self._temporary_directory = temporary_directory

    def bake(
        self,
        lod_object: Any,
        lod_data: TreeMeshData,
        axis: Vector3,
        folder: SpeciesFolder,
        collection: Any,
    ) -> Any:
        frame = self._frame_measure.measure(lod_data, axis)
        self._render_textures(lod_object, frame, folder)
        return self._mesh_builder.build(
            folder.billboard_asset_name,
            collection,
            [(self._mesher.mesh(frame), BILLBOARD_SLOT)],
        )

    def _render_textures(self, lod_object: Any, frame: BillboardFrame, folder: SpeciesFolder) -> None:
        with ExitStack() as cleanup:
            pass_materials = self._pass_materials_factory(folder)
            cleanup.callback(pass_materials.remove)
            scene = self._scene_factory(lod_object, frame)
            cleanup.callback(scene.close)
            temporary = cleanup.enter_context(self._temporary_directory())
            renderer = self._renderer_factory(scene, lod_object, Path(temporary), folder)
            renderer.render(RenderPass(COLOUR_MAP_SUFFIX, True, COLOUR_VIEW_TRANSFORM, pass_materials.colour()))
            renderer.render(RenderPass(NORMAL_MAP_SUFFIX, False, DATA_VIEW_TRANSFORM, pass_materials.normal()))


def create_billboard_baker(mesh_builder: MeshBuilder) -> BillboardBaker:
    import bpy
    from mathutils import Vector

    return BillboardBaker(
        BillboardFrameMeasure(),
        BillboardMesher(),
        mesh_builder,
        create_pass_materials,
        partial(BakeScene, bpy, Vector),
        partial(PassRenderer, create_atlas_composer()),
        tempfile.TemporaryDirectory,
    )
