import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest_mock

from tests.constants import ADAPTER_FBX_FILE_NAME
from treegen.blender.fbx_exporter import FbxExporter, create_fbx_exporter


def test_export(bpy: MagicMock, tmp_path: Path, mocker: pytest_mock.MockerFixture) -> None:
    others = [mocker.MagicMock(), mocker.MagicMock()]
    view_layer = bpy.context.view_layer
    view_layer.objects = mocker.MagicMock()
    view_layer.objects.__iter__.return_value = iter(others)
    mesh_object = mocker.MagicMock()
    path = tmp_path / "export" / ADAPTER_FBX_FILE_NAME

    assert path == FbxExporter(bpy).export(mesh_object, path)

    assert path.parent.is_dir() is True
    for other in others:
        other.select_set.assert_called_once_with(False)
    mesh_object.select_set.assert_called_once_with(True)
    assert mesh_object == view_layer.objects.active
    bpy.ops.export_scene.fbx.assert_called_once_with(
        filepath=str(path),
        use_selection=True,
        object_types={"MESH"},
        path_mode="STRIP",
    )


def test_create_fbx_exporter(bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    modules = mocker.patch.dict(sys.modules, {"bpy": bpy})
    exporter_class = mocker.patch("treegen.blender.fbx_exporter.FbxExporter")

    assert exporter_class.return_value == create_fbx_exporter()

    exporter_class.assert_called_once_with(modules["bpy"])
