from pathlib import Path

import bpy


class FbxExporter:
    def export(self, mesh_object: bpy.types.Object, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        view_layer = bpy.context.view_layer
        for scene_object in view_layer.objects:
            scene_object.select_set(False)
        mesh_object.select_set(True)
        view_layer.objects.active = mesh_object
        bpy.ops.export_scene.fbx(filepath=str(path), use_selection=True, object_types={"MESH"}, path_mode="STRIP")
        return path
