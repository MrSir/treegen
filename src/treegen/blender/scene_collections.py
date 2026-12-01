from typing import Any


class SceneCollections:
    def __init__(self, bpy: Any) -> None:
        self._bpy = bpy

    def fresh(self, name: str) -> Any:
        existing = self._bpy.data.collections.get(name)
        if existing is not None:
            self._remove(existing)
        collection = self._bpy.data.collections.new(name)
        self._bpy.context.scene.collection.children.link(collection)
        return collection

    def _remove(self, collection: Any) -> None:
        objects = list(collection.objects)
        data = [scene_object.data for scene_object in objects if scene_object.data is not None]
        self._bpy.data.batch_remove(objects + [collection])
        self._bpy.data.batch_remove([block for block in data if block.users == 0])


def create_scene_collections() -> SceneCollections:
    import bpy

    return SceneCollections(bpy)
