import sys
from unittest.mock import MagicMock

import pytest_mock

from treegen.blender.material_library import MaterialLibrary, create_material_library
from treegen.constants import BARK_SLOT, SLOT_PREVIEW_COLOURS


def test_slot_reuses_an_existing_material(bpy: MagicMock) -> None:
    assert bpy.data.materials.get.return_value == MaterialLibrary(bpy).slot(BARK_SLOT)

    bpy.data.materials.get.assert_called_once_with(BARK_SLOT)
    bpy.data.materials.new.assert_not_called()


def test_slot_creates_a_preview_coloured_material(bpy: MagicMock) -> None:
    bpy.data.materials.get.return_value = None
    material = bpy.data.materials.new.return_value

    assert material == MaterialLibrary(bpy).slot(BARK_SLOT)

    bpy.data.materials.new.assert_called_once_with(BARK_SLOT)
    assert SLOT_PREVIEW_COLOURS[BARK_SLOT] == material.diffuse_color


def test_create_material_library(bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    modules = mocker.patch.dict(sys.modules, {"bpy": bpy})
    library_class = mocker.patch("treegen.blender.material_library.MaterialLibrary")

    assert library_class.return_value == create_material_library()

    library_class.assert_called_once_with(modules["bpy"])
