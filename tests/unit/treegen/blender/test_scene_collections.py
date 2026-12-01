import sys
from unittest.mock import MagicMock

import pytest_mock

from tests.constants import ADAPTER_COLLECTION_NAME
from treegen.blender.scene_collections import SceneCollections, create_scene_collections

SCENE_COLLECTIONS = "treegen.blender.scene_collections"


def test_fresh_creates_a_linked_collection(bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    remove = mocker.patch(f"{SCENE_COLLECTIONS}.SceneCollections._remove")
    bpy.data.collections.get.return_value = None
    collection = bpy.data.collections.new.return_value

    assert collection == SceneCollections(bpy).fresh(ADAPTER_COLLECTION_NAME)

    bpy.data.collections.get.assert_called_once_with(ADAPTER_COLLECTION_NAME)
    remove.assert_not_called()
    bpy.data.collections.new.assert_called_once_with(ADAPTER_COLLECTION_NAME)
    bpy.context.scene.collection.children.link.assert_called_once_with(collection)


def test_fresh_removes_an_existing_collection(bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    remove = mocker.patch(f"{SCENE_COLLECTIONS}.SceneCollections._remove")

    assert bpy.data.collections.new.return_value == SceneCollections(bpy).fresh(ADAPTER_COLLECTION_NAME)

    remove.assert_called_once_with(bpy.data.collections.get.return_value)


def test_remove(bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    orphan = mocker.MagicMock(users=0)
    shared = mocker.MagicMock(users=1)
    objects = [mocker.MagicMock(data=orphan), mocker.MagicMock(data=shared), mocker.MagicMock(data=None)]
    collection = mocker.MagicMock()
    collection.objects = objects

    SceneCollections(bpy)._remove(collection)

    assert [mocker.call([*objects, collection]), mocker.call([orphan])] == bpy.data.batch_remove.call_args_list


def test_create_scene_collections(bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    modules = mocker.patch.dict(sys.modules, {"bpy": bpy})
    collections_class = mocker.patch(f"{SCENE_COLLECTIONS}.SceneCollections")

    assert collections_class.return_value == create_scene_collections()

    collections_class.assert_called_once_with(modules["bpy"])
