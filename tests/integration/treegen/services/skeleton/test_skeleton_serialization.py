import dataclasses
import json

from tests.constants import GENERATION_SEED, INTEGRATION_SAMPLE_STEMS
from treegen.constants import NO_PARENT
from treegen.services.generation.tree_generator import TreeGeneration, create_tree_generator
from treegen.services.skeleton.skeleton_serialization import SkeletonReader, SkeletonWriter
from treegen.services.species.species_parameters import SpeciesParameters, TrunkStems


def test_read_restores_written_skeleton(example_generation: TreeGeneration) -> None:
    written = json.loads(json.dumps(SkeletonWriter().write(example_generation.skeleton)))

    assert example_generation.skeleton == SkeletonReader().read(written)


def test_read_restores_written_multi_stem_skeleton(example_parameters: SpeciesParameters) -> None:
    trunk = dataclasses.replace(example_parameters.trunk, stems=TrunkStems(**INTEGRATION_SAMPLE_STEMS))  # type: ignore[arg-type]
    parameters = dataclasses.replace(example_parameters, trunk=trunk)
    skeleton = create_tree_generator().generate(parameters, GENERATION_SEED).skeleton
    written = json.loads(json.dumps(SkeletonWriter().write(skeleton)))

    assert INTEGRATION_SAMPLE_STEMS["count"] == len([node for node in skeleton.nodes if node.parent == NO_PARENT])
    assert skeleton == SkeletonReader().read(written)
