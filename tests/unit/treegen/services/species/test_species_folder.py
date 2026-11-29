from pathlib import Path

import pytest

from tests.constants import SPECIES_FOLDER_NAME
from treegen.services.species.species_folder import SpeciesFolder


@pytest.fixture
def species_root(tmp_path: Path) -> Path:
    return tmp_path / SPECIES_FOLDER_NAME


@pytest.fixture
def species_folder(species_root: Path) -> SpeciesFolder:
    return SpeciesFolder(species_root)


def test_name(species_folder: SpeciesFolder) -> None:
    assert SPECIES_FOLDER_NAME == species_folder.name


def test_parameters_path(species_root: Path, species_folder: SpeciesFolder) -> None:
    assert species_root / "oak.json" == species_folder.parameters_path


def test_blend_path(species_root: Path, species_folder: SpeciesFolder) -> None:
    assert species_root / "Oak.blend" == species_folder.blend_path


def test_lods_blend_path(species_root: Path, species_folder: SpeciesFolder) -> None:
    assert species_root / "Oak_LODs.blend" == species_folder.lods_blend_path


def test_reference_folder(species_root: Path, species_folder: SpeciesFolder) -> None:
    assert species_root / "Reference" == species_folder.reference_folder


def test_reference_render_path(species_root: Path, species_folder: SpeciesFolder) -> None:
    assert species_root / "Reference" / "front.png" == species_folder.reference_render_path("front")


def test_cards_atlas_path(species_root: Path, species_folder: SpeciesFolder) -> None:
    assert species_root / "Textures" / "cards_atlas.json" == species_folder.cards_atlas_path


def test_export_folder(species_root: Path, species_folder: SpeciesFolder) -> None:
    assert species_root / "Export" == species_folder.export_folder


def test_textures_folder(species_root: Path, species_folder: SpeciesFolder) -> None:
    assert species_root / "Textures" == species_folder.textures_folder


@pytest.mark.parametrize(("lod", "expected"), [(0, "SM_Tree_Oak_LOD0"), (3, "SM_Tree_Oak_LOD3")])
def test_lod_asset_name(lod: int, expected: str, species_folder: SpeciesFolder) -> None:
    assert expected == species_folder.lod_asset_name(lod)


def test_billboard_asset_name(species_folder: SpeciesFolder) -> None:
    assert "SM_Tree_Oak_Billboard" == species_folder.billboard_asset_name


def test_mesh_export_path(species_root: Path, species_folder: SpeciesFolder) -> None:
    assert species_root / "Export" / "SM_Tree_Oak_LOD1.fbx" == species_folder.mesh_export_path("SM_Tree_Oak_LOD1")


def test_billboard_texture_path(species_root: Path, species_folder: SpeciesFolder) -> None:
    assert species_root / "Export" / "T_Tree_Oak_Billboard_N.png" == species_folder.billboard_texture_path("N")


def test_source_texture_path(species_root: Path, species_folder: SpeciesFolder) -> None:
    assert species_root / "Textures" / "T_Tree_Oak_Bark_C.png" == species_folder.source_texture_path("Bark", "C")
