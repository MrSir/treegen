from pathlib import Path

import pytest
import pytest_mock

from tests.constants import BUILD_SEED
from treegen.services.build.build_request import BuildRequest, BuildRequestError, BuildRequestValidator
from treegen.services.species.species_folder import SpeciesFolder

VALIDATOR = "treegen.services.build.build_request.BuildRequestValidator"


@pytest.mark.parametrize("from_blend", [True, False])
def test_validate(from_blend: bool, species_folder: SpeciesFolder, mocker: pytest_mock.MockerFixture) -> None:
    check_folder = mocker.patch(f"{VALIDATOR}._check_folder")
    check_seed = mocker.patch(f"{VALIDATOR}._check_seed")
    relative = Path(species_folder.root, "..", species_folder.root.name)

    request = BuildRequestValidator().validate(relative, BUILD_SEED, from_blend)

    assert BuildRequest(
        folder=SpeciesFolder(species_folder.root.resolve()), seed=BUILD_SEED, from_blend=from_blend
    ) == (request)
    check_folder.assert_called_once_with(request.folder, from_blend)
    check_seed.assert_called_once_with(BUILD_SEED)


@pytest.mark.parametrize(
    ("write_blend", "from_blend"),
    [(False, False), (True, True)],
)
def test_check_folder_accepts(write_blend: bool, from_blend: bool, species_folder: SpeciesFolder) -> None:
    species_folder.parameters_path.write_text("{}", encoding="utf-8")
    if write_blend:
        species_folder.blend_path.write_bytes(b"")
    assert BuildRequestValidator._check_folder(species_folder, from_blend) is None


def test_check_folder_rejects_missing_folder(tmp_path: Path) -> None:
    folder = SpeciesFolder(tmp_path / "Missing")
    with pytest.raises(BuildRequestError) as error:
        BuildRequestValidator._check_folder(folder, False)
    assert f"species folder not found: {folder.root}" == str(error.value)


def test_check_folder_rejects_missing_parameters(species_folder: SpeciesFolder) -> None:
    with pytest.raises(BuildRequestError) as error:
        BuildRequestValidator._check_folder(species_folder, False)
    assert f"species parameter file not found: {species_folder.parameters_path}" == str(error.value)


def test_check_folder_rejects_missing_blend(species_folder: SpeciesFolder) -> None:
    species_folder.parameters_path.write_text("{}", encoding="utf-8")
    with pytest.raises(BuildRequestError) as error:
        BuildRequestValidator._check_folder(species_folder, True)
    assert f"species .blend not found for --from-blend: {species_folder.blend_path}" == str(error.value)


@pytest.mark.parametrize("seed", [0, BUILD_SEED, 2147483647])
def test_check_seed_accepts(seed: int) -> None:
    assert BuildRequestValidator._check_seed(seed) is None


@pytest.mark.parametrize("seed", [-1, 2147483648])
def test_check_seed_rejects(seed: int) -> None:
    with pytest.raises(BuildRequestError) as error:
        BuildRequestValidator._check_seed(seed)
    assert f"seed {seed} must be within 0..2147483647" == str(error.value)
