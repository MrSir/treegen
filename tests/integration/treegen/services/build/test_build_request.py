from pathlib import Path

import pytest

from tests.constants import BUILD_SEED
from treegen.services.build.build_request import BuildRequest, BuildRequestError, BuildRequestValidator
from treegen.services.species.species_folder import SpeciesFolder


@pytest.mark.parametrize("from_blend", [True, False])
def test_validate_accepts_complete_folder(from_blend: bool, species_folder: SpeciesFolder) -> None:
    species_folder.blend_path.write_bytes(b"")
    relative = Path(species_folder.root, "..", species_folder.root.name)

    request = BuildRequestValidator().validate(relative, BUILD_SEED, from_blend)

    assert BuildRequest(SpeciesFolder(species_folder.root.resolve()), BUILD_SEED, from_blend) == request


@pytest.mark.parametrize(
    ("remove_parameters", "from_blend", "seed", "problem"),
    [
        (True, False, BUILD_SEED, "species parameter file not found: {parameters}"),
        (False, True, BUILD_SEED, "species .blend not found for --from-blend: {blend}"),
        (False, False, -1, "seed -1 must be within 0..2147483647"),
    ],
)
def test_validate_rejects_incomplete_request(
    remove_parameters: bool,
    from_blend: bool,
    seed: int,
    problem: str,
    species_folder: SpeciesFolder,
) -> None:
    if remove_parameters:
        species_folder.parameters_path.unlink()
    resolved = SpeciesFolder(species_folder.root.resolve())

    with pytest.raises(BuildRequestError) as error:
        BuildRequestValidator().validate(species_folder.root, seed, from_blend)

    assert problem.format(parameters=resolved.parameters_path, blend=resolved.blend_path) == str(error.value)
