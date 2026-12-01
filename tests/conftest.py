import sys

from tests.constants import BLENDER_RUNNING_MODULE, BLENDER_TESTS_FOLDER

collect_ignore = [] if BLENDER_RUNNING_MODULE in sys.modules else [BLENDER_TESTS_FOLDER]
