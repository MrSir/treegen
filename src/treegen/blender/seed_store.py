import bpy

from treegen.constants import SEED_PROPERTY
from treegen.services.skeleton.skeleton_serialization import SkeletonFormatError


class SeedStore:
    def save(self, seed: int) -> None:
        bpy.context.scene[SEED_PROPERTY] = seed

    def load(self) -> int:
        scene = bpy.context.scene
        if SEED_PROPERTY not in scene:
            raise SkeletonFormatError(f"scene {scene.name} has no {SEED_PROPERTY} property")
        return int(scene[SEED_PROPERTY])
