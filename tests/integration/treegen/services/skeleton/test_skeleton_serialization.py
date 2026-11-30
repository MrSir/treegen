import json

from treegen.services.generation.tree_generator import TreeGeneration
from treegen.services.skeleton.skeleton_serialization import SkeletonReader, SkeletonWriter


def test_read_restores_written_skeleton(example_generation: TreeGeneration) -> None:
    written = json.loads(json.dumps(SkeletonWriter().write(example_generation.skeleton)))

    assert example_generation.skeleton == SkeletonReader().read(written)
