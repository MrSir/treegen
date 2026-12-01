import subprocess
from collections.abc import Callable, Sequence
from pathlib import Path

from treegen.constants import (
    ARGUMENT_SEPARATOR,
    BLENDER_BACKGROUND_ARGUMENTS,
    BLENDER_ENTRY_SCRIPT,
    BLENDER_PATH_ENVIRONMENT_VARIABLE,
)
from treegen.services.build.build_request import BuildRequest

CommandRunner = Callable[[Sequence[str]], int]


class BlenderLaunchError(RuntimeError):
    pass


def run_command(command: Sequence[str]) -> int:
    return subprocess.run(command, check=False).returncode


class BlenderLauncher:
    def __init__(self, entry_script: Path, runner: CommandRunner) -> None:
        self._entry_script = entry_script
        self._runner = runner

    def launch(self, blender: Path | None, request: BuildRequest) -> int:
        if blender is None:
            raise BlenderLaunchError(
                f"Blender executable not set: pass --blender or set {BLENDER_PATH_ENVIRONMENT_VARIABLE}",
            )
        try:
            return self._runner(self.command(blender, request))
        except OSError as error:
            raise BlenderLaunchError(f"cannot start Blender {blender}: {error.strerror}") from error

    def command(self, blender: Path, request: BuildRequest) -> list[str]:
        return [
            str(blender),
            *BLENDER_BACKGROUND_ARGUMENTS,
            str(self._entry_script),
            ARGUMENT_SEPARATOR,
            *self._script_arguments(request),
        ]

    @staticmethod
    def _script_arguments(request: BuildRequest) -> list[str]:
        arguments = ["--species-dir", str(request.folder.root), "--seed", str(request.seed)]
        if not request.from_blend:
            return arguments
        return [*arguments, "--from-blend"]


def create_blender_launcher() -> BlenderLauncher:
    from treegen import blender

    return BlenderLauncher(Path(blender.__file__).resolve().parent / BLENDER_ENTRY_SCRIPT, run_command)
