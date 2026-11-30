from dataclasses import dataclass
from pathlib import Path

from treegen.constants import SEED_LIMITS
from treegen.services.species.species_folder import SpeciesFolder


class BuildRequestError(ValueError):
    pass


@dataclass(frozen=True)
class BuildRequest:
    folder: SpeciesFolder
    seed: int
    from_blend: bool


class BuildRequestValidator:
    def validate(self, species_dir: Path, seed: int, from_blend: bool) -> BuildRequest:
        folder = SpeciesFolder(species_dir.resolve())
        self._check_folder(folder, from_blend)
        self._check_seed(seed)
        return BuildRequest(folder=folder, seed=seed, from_blend=from_blend)

    @staticmethod
    def _check_folder(folder: SpeciesFolder, from_blend: bool) -> None:
        if not folder.root.is_dir():
            raise BuildRequestError(f"species folder not found: {folder.root}")
        if not folder.parameters_path.is_file():
            raise BuildRequestError(f"species parameter file not found: {folder.parameters_path}")
        if from_blend and not folder.blend_path.is_file():
            raise BuildRequestError(f"species .blend not found for --from-blend: {folder.blend_path}")

    @staticmethod
    def _check_seed(seed: int) -> None:
        if SEED_LIMITS[0] <= seed <= SEED_LIMITS[1]:
            return
        raise BuildRequestError(f"seed {seed} must be within {SEED_LIMITS[0]}..{SEED_LIMITS[1]}")
