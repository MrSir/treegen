import bpy


class SceneCollections:
    def fresh(self, name: str) -> bpy.types.Collection:
        existing = bpy.data.collections.get(name)
        if existing is not None:
            self._remove(existing)
        collection = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(collection)
        return collection

    @staticmethod
    def _remove(collection: bpy.types.Collection) -> None:
        objects = list(collection.objects)
        data = [scene_object.data for scene_object in objects if scene_object.data is not None]
        bpy.data.batch_remove(objects + [collection])
        bpy.data.batch_remove([block for block in data if block.users == 0])
