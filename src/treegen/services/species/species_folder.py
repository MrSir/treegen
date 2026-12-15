from dataclasses import dataclass
from pathlib import Path

from treegen.constants import (
    BILLBOARD_ASSET_SUFFIX,
    BLEND_FILE_EXTENSION,
    CARDS_ATLAS_FILE_NAME,
    FBX_FILE_EXTENSION,
    LOD_ASSET_SUFFIX,
    LODS_BLEND_SUFFIX,
    PARAMETER_FILE_EXTENSION,
    PNG_FILE_EXTENSION,
    SPECIES_EXPORT_FOLDER,
    SPECIES_REFERENCE_A_FOLDER,
    SPECIES_REFERENCE_FOLDER,
    SPECIES_TEXTURES_FOLDER,
    TREE_MESH_PREFIX,
    TREE_TEXTURE_PREFIX,
)


@dataclass(frozen=True)
class SpeciesFolder:
    root: Path

    @property
    def name(self) -> str:
        return self.root.name

    @property
    def parameters_path(self) -> Path:
        return self.root / f"{self.name.lower()}{PARAMETER_FILE_EXTENSION}"

    @property
    def blend_path(self) -> Path:
        return self.root / f"{self.name}{BLEND_FILE_EXTENSION}"

    @property
    def lods_blend_path(self) -> Path:
        return self.root / f"{self.name}{LODS_BLEND_SUFFIX}{BLEND_FILE_EXTENSION}"

    @property
    def reference_folder(self) -> Path:
        return self.root / SPECIES_REFERENCE_FOLDER

    @property
    def reference_a_folder(self) -> Path:
        return self.root / SPECIES_REFERENCE_A_FOLDER

    def reference_render_path(self, view_name: str) -> Path:
        return self.reference_folder / f"{view_name}{PNG_FILE_EXTENSION}"

    @property
    def cards_atlas_path(self) -> Path:
        return self.textures_folder / CARDS_ATLAS_FILE_NAME

    @property
    def export_folder(self) -> Path:
        return self.root / SPECIES_EXPORT_FOLDER

    @property
    def textures_folder(self) -> Path:
        return self.root / SPECIES_TEXTURES_FOLDER

    def lod_asset_name(self, lod: int) -> str:
        return f"{TREE_MESH_PREFIX}{self.name}_{LOD_ASSET_SUFFIX}{lod}"

    @property
    def billboard_asset_name(self) -> str:
        return f"{TREE_MESH_PREFIX}{self.name}_{BILLBOARD_ASSET_SUFFIX}"

    def mesh_export_path(self, asset_name: str) -> Path:
        return self.export_folder / f"{asset_name}{FBX_FILE_EXTENSION}"

    def billboard_texture_path(self, map_suffix: str) -> Path:
        return (
            self.export_folder
            / f"{TREE_TEXTURE_PREFIX}{self.name}_{BILLBOARD_ASSET_SUFFIX}_{map_suffix}{PNG_FILE_EXTENSION}"
        )

    def source_texture_path(self, role: str, map_suffix: str) -> Path:
        return self.textures_folder / f"{TREE_TEXTURE_PREFIX}{self.name}_{role}_{map_suffix}{PNG_FILE_EXTENSION}"
