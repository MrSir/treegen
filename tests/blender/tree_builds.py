import shutil
from dataclasses import dataclass
from pathlib import Path

from tests.blender.scene_snapshot import SceneSnapshot, SceneSnapshotTaker
from treegen.blender.build_tree_command import create_build_tree_command
from treegen.services.build.build_request import BuildRequestValidator
from treegen.services.species.species_folder import SpeciesFolder


@dataclass(frozen=True)
class BuiltTree:
    folder: SpeciesFolder
    snapshot: SceneSnapshot


class TreeBuilds:
    def __init__(self, species_path: Path) -> None:
        self._species_path = species_path

    def species_folder(self, root: Path, name: str) -> Path:
        folder = root / name
        folder.mkdir()
        shutil.copy(self._species_path, SpeciesFolder(folder).parameters_path)
        return folder

    def build(self, folder: Path, seed: int, from_blend: bool = False) -> BuiltTree:
        request = BuildRequestValidator().validate(folder, seed, from_blend)
        create_build_tree_command().run(request)
        return BuiltTree(request.folder, SceneSnapshotTaker().scene())
