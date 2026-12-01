from pathlib import Path

import pytest

from tests.blender.tree_builds import BuiltTree, TreeBuilds
from tests.constants import (
    BLENDER_EXAMPLE_SPECIES,
    BLENDER_REFERENCE_SEED,
    BLENDER_TREES_FOLDER,
    SPECIES_EXAMPLE_FILE_NAME,
    SPECIES_EXAMPLES_FOLDER,
)
from treegen.services.generation.tree_generator import TreeGeneration, TreeGenerator, create_tree_generator
from treegen.services.species.species_parameter_reader import SpeciesParameterReader
from treegen.services.species.species_parameters import SpeciesParameters


@pytest.fixture(scope="session")
def example_species_path() -> Path:
    return Path(__file__).resolve().parents[2] / SPECIES_EXAMPLES_FOLDER / SPECIES_EXAMPLE_FILE_NAME


@pytest.fixture(scope="session")
def example_parameters(example_species_path: Path) -> SpeciesParameters:
    return SpeciesParameterReader().read_file(example_species_path)


@pytest.fixture(scope="session")
def tree_generator() -> TreeGenerator:
    return create_tree_generator()


@pytest.fixture(scope="session")
def reference_generation(tree_generator: TreeGenerator, example_parameters: SpeciesParameters) -> TreeGeneration:
    return tree_generator.generate(example_parameters, BLENDER_REFERENCE_SEED)


@pytest.fixture(scope="session")
def tree_builds(example_species_path: Path) -> TreeBuilds:
    return TreeBuilds(example_species_path)


@pytest.fixture(scope="session")
def built_example(tmp_path_factory: pytest.TempPathFactory, tree_builds: TreeBuilds) -> BuiltTree:
    folder = tree_builds.species_folder(tmp_path_factory.mktemp(BLENDER_TREES_FOLDER), BLENDER_EXAMPLE_SPECIES)
    return tree_builds.build(folder, BLENDER_REFERENCE_SEED)
