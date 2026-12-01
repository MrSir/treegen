from pathlib import Path
from typing import Any

from treegen.constants import (
    BAKE_SCENE_NAME,
    BILLBOARD_CAMERA_DISTANCE_FACTOR,
    BILLBOARD_RENDER_SAMPLES,
    BILLBOARD_TEXTURE_SIZE,
    BILLBOARD_VIEW_DIRECTIONS,
    FLAT_NORMAL_COLOUR,
    RENDER_ENGINE,
)
from treegen.services.geometry.vector_math import Vector3
from treegen.services.meshing.billboard_mesher import BillboardFrame


class BakeScene:
    def __init__(self, bpy: Any, vector: Any, target_object: Any, frame: BillboardFrame) -> None:
        self._bpy = bpy
        self._vector = vector
        self._frame = frame
        self._scene = self._bpy.data.scenes.new(BAKE_SCENE_NAME)
        self._scene.collection.objects.link(target_object)
        self._camera = self._create_camera()
        self._world = self._bpy.data.worlds.new(BAKE_SCENE_NAME)
        self._scene.world = self._world
        self._configure_render()

    def render(self, view_direction: Vector3, film_transparent: bool, view_transform: str, path: Path) -> Path:
        self._aim(view_direction)
        render = self._scene.render
        render.film_transparent = film_transparent
        self._scene.view_settings.view_transform = view_transform
        render.filepath = str(path)
        self._bpy.ops.render.render(write_still=True, scene=self._scene.name)
        return path

    def close(self) -> None:
        camera_data = self._camera.data
        self._bpy.data.batch_remove([self._scene, self._camera, camera_data, self._world])

    def _create_camera(self) -> Any:
        camera_data = self._bpy.data.cameras.new(BAKE_SCENE_NAME)
        camera_data.type = "ORTHO"
        camera_data.sensor_fit = "AUTO"
        camera_data.ortho_scale = max(2.0 * self._frame.radius, self._frame.height)
        camera_data.clip_start = 0.01
        camera_data.clip_end = 2.0 * self._distance()
        camera = self._bpy.data.objects.new(BAKE_SCENE_NAME, camera_data)
        self._scene.collection.objects.link(camera)
        self._scene.camera = camera
        return camera

    def _configure_render(self) -> None:
        self._set_background(FLAT_NORMAL_COLOUR)
        self._scene.render.engine = RENDER_ENGINE
        self._scene.eevee.taa_render_samples = BILLBOARD_RENDER_SAMPLES
        render = self._scene.render
        render.resolution_x = BILLBOARD_TEXTURE_SIZE // len(BILLBOARD_VIEW_DIRECTIONS)
        render.resolution_y = BILLBOARD_TEXTURE_SIZE
        render.resolution_percentage = 100
        self._set_pixel_aspect(render)
        render.use_compositing = False
        render.use_sequencer = False
        render.image_settings.file_format = "PNG"
        render.image_settings.color_mode = "RGBA"
        render.image_settings.color_depth = "8"
        self._scene.view_settings.look = "None"
        self._scene.view_settings.exposure = 0.0
        self._scene.view_settings.gamma = 1.0

    def _set_background(self, colour: tuple[float, float, float, float]) -> None:
        self._world.color = colour[:3]
        if self._world.node_tree is None:
            return
        for node in self._world.node_tree.nodes:
            if node.type == "BACKGROUND":
                node.inputs["Color"].default_value = colour

    def _set_pixel_aspect(self, render: Any) -> None:
        ratio = (2.0 * self._frame.radius / self._frame.height) / (render.resolution_x / render.resolution_y)
        render.pixel_aspect_x = max(ratio, 1.0)
        render.pixel_aspect_y = max(1.0 / ratio, 1.0)

    def _aim(self, view_direction: Vector3) -> None:
        direction = self._vector(view_direction)
        self._camera.location = self._vector(self._frame.centre()) - direction * self._distance()
        self._camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    def _distance(self) -> float:
        return BILLBOARD_CAMERA_DISTANCE_FACTOR * (self._frame.radius + self._frame.height)
