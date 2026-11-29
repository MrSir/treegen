from pathlib import Path
from typing import Any

from treegen.blender.atlas_composer import AtlasComposer
from treegen.blender.billboard_baker import BillboardBaker
from treegen.blender.blend_file import BlendFile
from treegen.blender.fbx_exporter import FbxExporter
from treegen.blender.lod_view_file import LodViewFile
from treegen.blender.material_library import MaterialLibrary
from treegen.blender.mesh_builder import MeshBuilder
from treegen.blender.pass_materials import PassMaterials
from treegen.blender.scene_collections import SceneCollections
from treegen.blender.seed_store import SeedStore
from treegen.blender.skeleton_curves import SkeletonCurves
from treegen.blender.textured_materials import TexturedMaterials
from treegen.constants import BARK_SLOT, BILLBOARD_COLLECTION, CARDS_SLOT, LOD_COLLECTION_PREFIX
from treegen.services.build.build_request import BuildRequest
from treegen.services.generation.tree_generator import TreeGeneration, TreeGenerator, create_tree_generator
from treegen.services.meshing.billboard_mesher import BillboardFrameMeasure, BillboardMesher
from treegen.services.meshing.mesh_data import TreeMeshData
from treegen.services.meshing.mesh_merger import MeshMerger
from treegen.services.skeleton.skeleton_serialization import SkeletonReader
from treegen.services.species.species_folder import SpeciesFolder
from treegen.services.species.species_parameter_reader import SpeciesParameterReader
from treegen.services.species.species_parameters import SpeciesParameters


class BuildTreeCommand:
    def __init__(
        self,
        parameter_reader: SpeciesParameterReader,
        generator: TreeGenerator,
        blend_file: BlendFile,
        curves: SkeletonCurves,
        seed_store: SeedStore,
        collections: SceneCollections,
        mesh_builder: MeshBuilder,
        baker: BillboardBaker,
        exporter: FbxExporter,
        view_file: LodViewFile,
    ) -> None:
        self._parameter_reader = parameter_reader
        self._generator = generator
        self._blend_file = blend_file
        self._curves = curves
        self._seed_store = seed_store
        self._collections = collections
        self._mesh_builder = mesh_builder
        self._baker = baker
        self._exporter = exporter
        self._view_file = view_file

    def run(self, request: BuildRequest) -> None:
        parameters = self._parameter_reader.read_file(request.folder.parameters_path)
        generation = self._generation(request, parameters)
        lod_objects = [self._lod_object(request.folder, lod) for lod in generation.lods]
        billboard = self._baker.bake(
            lod_objects[0],
            generation.lods[0],
            generation.skeleton.nodes[0].position,
            request.folder,
            self._collections.fresh(BILLBOARD_COLLECTION),
        )
        for mesh_object in lod_objects + [billboard]:
            self._report(
                mesh_object,
                self._exporter.export(mesh_object, request.folder.mesh_export_path(mesh_object.name)),
            )
        print(f"treegen: LOD view -> {self._view_file.save(request.folder, lod_objects)}")

    def _generation(self, request: BuildRequest, parameters: SpeciesParameters) -> TreeGeneration:
        if request.from_blend:
            self._blend_file.open(request.folder.blend_path)
            return self._generator.generate(parameters, self._seed_store.load(), self._curves.read())
        self._blend_file.reset()
        generation = self._generator.generate(parameters, request.seed)
        self._curves.write(generation.skeleton)
        self._seed_store.save(request.seed)
        self._blend_file.save(request.folder.blend_path)
        return generation

    def _lod_object(self, folder: SpeciesFolder, lod: TreeMeshData) -> Any:
        return self._mesh_builder.build(
            folder.lod_asset_name(lod.lod),
            self._collections.fresh(f"{LOD_COLLECTION_PREFIX}{lod.lod}"),
            [(lod.bark, BARK_SLOT), (lod.cards, CARDS_SLOT)],
        )

    @staticmethod
    def _report(mesh_object: Any, path: Path) -> None:
        print(
            f"treegen: {mesh_object.name} {len(mesh_object.data.polygons)} triangles -> {path} "
            f"({path.stat().st_size} bytes)",
        )


def create_build_tree_command() -> BuildTreeCommand:
    collections = SceneCollections()
    mesh_builder = MeshBuilder(MaterialLibrary(), MeshMerger())
    blend_file = BlendFile()
    return BuildTreeCommand(
        parameter_reader=SpeciesParameterReader(),
        generator=create_tree_generator(),
        blend_file=blend_file,
        curves=SkeletonCurves(collections, SkeletonReader()),
        seed_store=SeedStore(),
        collections=collections,
        mesh_builder=mesh_builder,
        baker=BillboardBaker(BillboardFrameMeasure(), BillboardMesher(), mesh_builder, PassMaterials, AtlasComposer()),
        exporter=FbxExporter(),
        view_file=LodViewFile(blend_file, TexturedMaterials()),
    )
