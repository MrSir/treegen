from pathlib import Path
from unittest.mock import MagicMock

import pytest
import pytest_mock

from treegen.blender.bake_scene import BakeScene
from treegen.constants import (
    BAKE_SCENE_NAME,
    BILLBOARD_RENDER_SAMPLES,
    BILLBOARD_VIEW_DIRECTIONS,
    COLOUR_VIEW_TRANSFORM,
    FLAT_NORMAL_COLOUR,
    RENDER_ENGINE,
)
from treegen.services.meshing.billboard_mesher import BillboardFrame

BAKE_SCENE = "treegen.blender.bake_scene.BakeScene"


@pytest.fixture
def target_object(mocker: pytest_mock.MockerFixture) -> MagicMock:
    return mocker.MagicMock()


@pytest.fixture
def bake_scene(
    bpy: MagicMock, vector: MagicMock, target_object: MagicMock, billboard_frame: BillboardFrame
) -> BakeScene:
    scene = BakeScene(bpy, vector, target_object, billboard_frame)
    bpy.reset_mock()
    vector.reset_mock()
    return scene


def test_init(
    bpy: MagicMock,
    vector: MagicMock,
    target_object: MagicMock,
    billboard_frame: BillboardFrame,
    mocker: pytest_mock.MockerFixture,
) -> None:
    create_camera = mocker.patch(f"{BAKE_SCENE}._create_camera")
    configure_render = mocker.patch(f"{BAKE_SCENE}._configure_render")
    scene = bpy.data.scenes.new.return_value

    BakeScene(bpy, vector, target_object, billboard_frame)

    bpy.data.scenes.new.assert_called_once_with(BAKE_SCENE_NAME)
    scene.collection.objects.link.assert_called_once_with(target_object)
    create_camera.assert_called_once()
    bpy.data.worlds.new.assert_called_once_with(BAKE_SCENE_NAME)
    assert bpy.data.worlds.new.return_value == scene.world
    configure_render.assert_called_once()


def test_render(bake_scene: BakeScene, bpy: MagicMock, tmp_path: Path, mocker: pytest_mock.MockerFixture) -> None:
    aim = mocker.patch(f"{BAKE_SCENE}._aim")
    scene = bpy.data.scenes.new.return_value
    path = tmp_path / "view.png"

    assert path == bake_scene.render(BILLBOARD_VIEW_DIRECTIONS[0], True, COLOUR_VIEW_TRANSFORM, path)

    aim.assert_called_once_with(BILLBOARD_VIEW_DIRECTIONS[0])
    assert scene.render.film_transparent is True
    assert COLOUR_VIEW_TRANSFORM == scene.view_settings.view_transform
    assert str(path) == scene.render.filepath
    bpy.ops.render.render.assert_called_once_with(write_still=True, scene=scene.name)


def test_close(bake_scene: BakeScene, bpy: MagicMock) -> None:
    camera = bpy.data.objects.new.return_value

    bake_scene.close()

    bpy.data.batch_remove.assert_called_once_with(
        [bpy.data.scenes.new.return_value, camera, camera.data, bpy.data.worlds.new.return_value],
    )


def test_create_camera(bake_scene: BakeScene, bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    distance = mocker.patch(f"{BAKE_SCENE}._distance", return_value=10.0)
    camera_data = bpy.data.cameras.new.return_value
    camera = bpy.data.objects.new.return_value
    scene = bpy.data.scenes.new.return_value

    assert camera == bake_scene._create_camera()

    distance.assert_called_once()
    bpy.data.cameras.new.assert_called_once_with(BAKE_SCENE_NAME)
    assert ("ORTHO", "AUTO", 8.0, 0.01, 20.0) == (
        camera_data.type,
        camera_data.sensor_fit,
        camera_data.ortho_scale,
        camera_data.clip_start,
        camera_data.clip_end,
    )
    bpy.data.objects.new.assert_called_once_with(BAKE_SCENE_NAME, camera_data)
    scene.collection.objects.link.assert_called_once_with(camera)
    assert camera == scene.camera


def test_configure_render(bake_scene: BakeScene, bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    set_background = mocker.patch(f"{BAKE_SCENE}._set_background")
    set_pixel_aspect = mocker.patch(f"{BAKE_SCENE}._set_pixel_aspect")
    scene = bpy.data.scenes.new.return_value
    render = scene.render

    bake_scene._configure_render()

    set_background.assert_called_once_with(FLAT_NORMAL_COLOUR)
    assert (RENDER_ENGINE, BILLBOARD_RENDER_SAMPLES) == (render.engine, scene.eevee.taa_render_samples)
    assert (512, 1024, 100) == (render.resolution_x, render.resolution_y, render.resolution_percentage)
    set_pixel_aspect.assert_called_once_with(render)
    assert (False, False) == (render.use_compositing, render.use_sequencer)
    assert ("PNG", "RGBA", "8") == (
        render.image_settings.file_format,
        render.image_settings.color_mode,
        render.image_settings.color_depth,
    )
    assert ("None", 0.0, 1.0) == (scene.view_settings.look, scene.view_settings.exposure, scene.view_settings.gamma)


def test_set_background(bake_scene: BakeScene, bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    world = bpy.data.worlds.new.return_value
    background = mocker.MagicMock(type="BACKGROUND")
    background.inputs = {"Color": mocker.MagicMock()}
    emission = mocker.MagicMock(type="EMISSION")
    emission.inputs = {"Color": mocker.MagicMock(default_value=None)}
    world.node_tree.nodes = [background, emission]

    bake_scene._set_background(FLAT_NORMAL_COLOUR)

    assert FLAT_NORMAL_COLOUR[:3] == world.color
    assert FLAT_NORMAL_COLOUR == background.inputs["Color"].default_value
    assert emission.inputs["Color"].default_value is None


def test_set_background_without_node_tree(bake_scene: BakeScene, bpy: MagicMock) -> None:
    world = bpy.data.worlds.new.return_value
    world.node_tree = None

    bake_scene._set_background(FLAT_NORMAL_COLOUR)

    assert FLAT_NORMAL_COLOUR[:3] == world.color


@pytest.mark.parametrize(
    ("resolution", "expected"),
    [((512, 1024), (1.5, 1.0)), ((1500, 1000), (1.0, 2.0))],
)
def test_set_pixel_aspect(
    resolution: tuple[int, int],
    expected: tuple[float, float],
    bake_scene: BakeScene,
    mocker: pytest_mock.MockerFixture,
) -> None:
    render = mocker.MagicMock(resolution_x=resolution[0], resolution_y=resolution[1])

    bake_scene._set_pixel_aspect(render)

    assert pytest.approx(expected) == (render.pixel_aspect_x, render.pixel_aspect_y)


def test_aim(
    bake_scene: BakeScene,
    bpy: MagicMock,
    vector: MagicMock,
    billboard_frame: BillboardFrame,
    mocker: pytest_mock.MockerFixture,
) -> None:
    distance = mocker.patch(f"{BAKE_SCENE}._distance", return_value=10.0)
    direction = mocker.MagicMock()
    centre = mocker.MagicMock()
    vector.side_effect = [direction, centre]
    camera = bpy.data.objects.new.return_value

    bake_scene._aim(BILLBOARD_VIEW_DIRECTIONS[1])

    distance.assert_called_once()
    assert [mocker.call(BILLBOARD_VIEW_DIRECTIONS[1]), mocker.call(billboard_frame.centre())] == vector.call_args_list
    direction.__mul__.assert_called_once_with(10.0)
    centre.__sub__.assert_called_once_with(direction.__mul__.return_value)
    assert centre.__sub__.return_value == camera.location
    direction.to_track_quat.assert_called_once_with("-Z", "Y")
    assert direction.to_track_quat.return_value.to_euler.return_value == camera.rotation_euler


def test_distance(bake_scene: BakeScene) -> None:
    assert 22.0 == bake_scene._distance()
