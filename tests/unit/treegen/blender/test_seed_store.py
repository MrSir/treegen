import sys
from unittest.mock import MagicMock

import pytest
import pytest_mock

from tests.constants import ADAPTER_SCENE_NAME, ADAPTER_SEED
from treegen.blender.seed_store import SeedStore, create_seed_store
from treegen.constants import SEED_PROPERTY
from treegen.services.skeleton.skeleton_serialization import SkeletonFormatError


def test_save(bpy: MagicMock) -> None:
    bpy.context.scene = {}

    SeedStore(bpy).save(ADAPTER_SEED)

    assert {SEED_PROPERTY: ADAPTER_SEED} == bpy.context.scene


def test_load(bpy: MagicMock) -> None:
    bpy.context.scene.__contains__.return_value = True
    bpy.context.scene.__getitem__.return_value = float(ADAPTER_SEED)

    assert ADAPTER_SEED == SeedStore(bpy).load()

    bpy.context.scene.__contains__.assert_called_once_with(SEED_PROPERTY)
    bpy.context.scene.__getitem__.assert_called_once_with(SEED_PROPERTY)


def test_load_rejects_a_scene_without_a_seed(bpy: MagicMock) -> None:
    bpy.context.scene.__contains__.return_value = False
    bpy.context.scene.name = ADAPTER_SCENE_NAME

    with pytest.raises(SkeletonFormatError, match=f"scene {ADAPTER_SCENE_NAME} has no {SEED_PROPERTY} property"):
        SeedStore(bpy).load()


def test_create_seed_store(bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    modules = mocker.patch.dict(sys.modules, {"bpy": bpy})
    store_class = mocker.patch("treegen.blender.seed_store.SeedStore")

    assert store_class.return_value == create_seed_store()

    store_class.assert_called_once_with(modules["bpy"])
