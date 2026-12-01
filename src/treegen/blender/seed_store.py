from typing import Any

from treegen.constants import SEED_PROPERTY
from treegen.services.skeleton.skeleton_serialization import SkeletonFormatError


class SeedStore:
    def __init__(self, bpy: Any) -> None:
        self._bpy = bpy

    def save(self, seed: int) -> None:
        self._bpy.context.scene[SEED_PROPERTY] = seed

    def load(self) -> int:
        scene = self._bpy.context.scene
        if SEED_PROPERTY not in scene:
            raise SkeletonFormatError(f"scene {scene.name} has no {SEED_PROPERTY} property")
        return int(scene[SEED_PROPERTY])


def create_seed_store() -> SeedStore:
    import bpy

    return SeedStore(bpy)
