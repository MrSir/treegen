# Development

How to work on treegen itself: setup, checks, tests, CI and the coding rules. The structure of the code is described in [Architecture](Architecture).

## Setup

```bash
git clone <treegen repository url> treegen
cd treegen
poetry install          # runtime + dev dependencies into ./.venv
```

Dev dependencies:

| Package | Version | Use |
|---|---|---|
| `ruff` | `>=0.17.6,<0.18` | Linting and formatting |
| `mypy` | `^2.4.1` | Type checking |
| `pytest` | `>=9.2,<10` | Tests |
| `pytest-mock` | `^3.17` | The `mocker` fixture |
| `pytest-cov` | `^7.1` | Coverage |

## Checks

Run all four before you push. CI runs the same ones.

```bash
poetry run ruff check                 # lint
poetry run ruff format --check        # formatting (use `ruff format` to fix)
poetry run mypy src tests             # types
poetry run pytest tests               # tests
```

With coverage:

```bash
poetry run pytest tests --cov=treegen --cov-report=term-missing:skip-covered
```

On Windows, pytest may fail to use its default temp folder. Point it at a private one:

```powershell
poetry run pytest tests -p no:cacheprovider --basetemp="$env:TEMP\treegen-pytest"
```

### Tool configuration (`pyproject.toml`)

- **ruff:** targets `py311`, line length 120, preview mode. Rules: `E F I W ARG A COM C4 PIE T20 PT`. `print` is allowed in `blender/`, and `entry.py` may import after its `sys.path` edit.
- **mypy:** `python_version = "3.11"`, `disallow_untyped_defs`, `disallow_incomplete_defs`, `warn_unused_ignores`. `bpy`, `mathutils` and `numpy` are treated as untyped.
- **coverage:** branch coverage, with `tests/` omitted.

The 3.11 targets matter. `services/` and `blender/` also run in Blender's 3.13.13 and Unreal's Python 3.11.8, so ruff and mypy must catch 3.12+ syntax.

## Tests

```
tests/
  constants.py              test-only constants (separate from src constants)
  conftest.py               keeps tests/blender out of normal pytest runs
  unit/treegen/…            mirrors src/treegen; collaborators are mocked
  integration/treegen/…     mirrors src/treegen; only the lowest level is mocked
  blender/…                 headless-Blender smoke tests + run_blender_tests.py
```

`poetry run pytest tests` runs the unit and integration trees, which cover all of `src/treegen`, `blender/` included. The `blender/` adapters take `bpy`, `mathutils.Vector`, `numpy`, `tempfile` and their collaborators through their constructors, so their tests pass a `mocker.MagicMock` for each. None of these tests need Blender.

Fixtures are shared through `conftest.py` files in the test folders, for example `tests/unit/treegen/services/lod/conftest.py`. Look for an existing fixture before you write a new one.

Tests use only this repository's data, such as `examples/example_broadleaf.json` and fixtures under `tests/`, and never a game's data.

### Blender smoke tests

`tests/blender/` is a deliberately small smoke layer of six tests that run inside headless Blender against the real `bpy`: an end-to-end build of the example species, two `--from-blend` round trips, FBX export, the billboard bake and the textured LOD view file. `tests/conftest.py` skips the folder unless `bpy` is importable, so `poetry run pytest tests` never collects it. Keep the layer small; new adapter coverage goes in the unit and integration trees.

Install pytest for Blender's bundled Python into a folder of your choice, then run the runner script inside Blender from the repository root:

```bash
/path/to/blender/<version>/python/bin/python -m pip install --target /tmp/blender-site pytest
/path/to/blender -b --factory-startup --python-exit-code 1 \
  --python tests/blender/run_blender_tests.py -- --site-packages /tmp/blender-site
```

`run_blender_tests.py` options, all after `--`:

| Option | Meaning |
|---|---|
| `--site-packages DIR` | Folder with pytest installed for Blender's Python. Added to `sys.path`. |
| `--basetemp DIR` | Folder for pytest's temporary files. |
| `--junitxml FILE` | Write a JUnit report. |

The runner turns every `DeprecationWarning` into an error, so a Blender API deprecation fails the run.

### Test style rules

- Plain pytest functions. No test classes, no `unittest`.
- Mock only with `mocker: pytest_mock.MockerFixture`, never with `monkeypatch`.
- Assign every `mocker.patch(...)` to a variable and assert on it.
- Use `mocker.MagicMock`, not `Mock` or `create_autospec`.
- For properties, use `mocker.patch("full.path.Class.prop", new_callable=mocker.PropertyMock)`.
- Patch names where the module under test looks them up.
- Write assertions as `assert expected == actual`. Use `is` / `is not` for booleans and `None`, and `assert_called_once()` for calls without arguments.
- Use `pytest.mark.parametrize` for cases that differ only in their inputs. List only the changing values. Parametrized arguments come before fixtures and are type-hinted.
- Each test covers a single method.
- **Unit tests** mock the methods of collaborating classes. **Integration tests** mock only the lowest level.
- Tests are written in a different session from the code they test.

Example:

```python
from pathlib import Path

import pytest
from pytest_mock import MockerFixture

from treegen.services.build.blender_launcher import BlenderLauncher
from treegen.services.build.build_request import BuildRequest
from treegen.services.lod.lod_reducer import CardShareLimit
from treegen.services.species.species_folder import SpeciesFolder


@pytest.mark.parametrize(("bark_triangles", "expected"), [(0, 0), (60, 69), (600, 699)])
def test_max_cards(bark_triangles: int, expected: int) -> None:
    assert expected == CardShareLimit(0.7).max_cards(bark_triangles)


def test_launch_returns_runner_exit_code(mocker: MockerFixture) -> None:
    runner = mocker.MagicMock(return_value=0)
    command = mocker.patch.object(BlenderLauncher, "command", return_value=["blender"])
    request = BuildRequest(SpeciesFolder(Path("Oak")), 1, False)

    assert 0 == BlenderLauncher(Path("entry.py"), runner).launch(Path("blender"), request)
    command.assert_called_once_with(Path("blender"), request)
    runner.assert_called_once_with(["blender"])
```

## Code rules

These come from `CLAUDE.md` and apply to production and test code alike:

- No comments or docstrings, and no file-name header comments.
- Early returns instead of deep nesting and `else`.
- Call short functions where they are needed instead of storing them in explanatory variables.
- Object-oriented, SOLID, one responsibility per method. Dependencies come in through constructors, and `create_*` factories wire the defaults.
- Every shared constant is defined once in `src/treegen/constants.py` and holds only generic values. Numbers describing one game's tree belong in that game's species file. Test constants live in `tests/constants.py`.
- Every function is fully type-annotated.
- Import by full package path (`from treegen.services.lod.lod_reducer import LodReducer`). Only `blender/entry.py` edits `sys.path`.
- `services/` never imports `bpy`, `mathutils` or `numpy`.
- Python 3.11 compatible: no `type X = …`, no PEP 695 generics. Use `TypeAlias` and `TypeVar`.
- The core has no third-party runtime dependencies. Typer is used only in `cli/`.
- No game data and no paths into a game repository.

## Continuous integration

`.github/workflows/ci.yml` runs on pushes and pull requests to `main`, as five parallel jobs:

| Job | Command |
|---|---|
| `lint` | `poetry run ruff check --config=pyproject.toml` |
| `format` | `poetry run ruff format --check --config=pyproject.toml` |
| `typecheck` | `poetry run mypy src tests` |
| `tests-unit` | `poetry run pytest ./tests/unit --cov=treegen …`, then upload coverage and test results to Codecov with the `unit` flag |
| `tests-integration` | `poetry run pytest ./tests/integration --cov=treegen …`, then upload with the `integration` flag |

CI doesn't run the Blender smoke tests.

Every job uses the composite action `.github/actions/setup-poetry`. It installs Python 3.14 and Poetry 2.3.3, restores `.venv` from a cache keyed on `poetry.lock` and `pyproject.toml`, and runs `poetry install` on a cache miss.

The Codecov uploads need a `CODECOV_TOKEN` repository secret.

Two more workflows run on pushes to `main`:

- `release.yml` creates a GitHub release when the head commit message starts with `MAJOR`, `MINOR` or `PATCH`, bumping that part of the latest release tag.
- `wiki.yml` copies `wiki/` to the repository's GitHub wiki when `wiki/` changes.

## Working on the Blender side

- `blender/entry.py` is the only entry point Blender runs. It adds `src/` to `sys.path` and sets `sys.dont_write_bytecode`, so Blender's Python leaves no `.pyc` files in the source tree.
- To debug a build interactively, open Blender with a console and run the same script:
  ```bash
  blender --factory-startup --python src/treegen/blender/entry.py -- --species-dir /path/to/Oak --seed 1
  ```
  Without `-b`, Blender stays open after the build, so you can inspect the scene. Note that `<Species>.blend` and the LOD view file are saved as usual.
- Keep `bpy` calls in small adapter classes and pass them pure data from `services/`. Anything testable without Blender belongs in `services/`.
- An adapter takes `bpy`, `mathutils.Vector`, `numpy`, `tempfile` and its collaborators through its constructor, typed `Any` where the module has no stubs. Only its `create_*` factory imports the real modules, inside the function.
- Use only Blender 5.0+ API. Don't use `Material.use_nodes` (deprecated in 5.0, removed in 6.0); a material always has a `node_tree`.

## Contributing

The maintainer handles version control. Changes reach games when the maintainer updates the submodule pointer in each game repository. See [Game Integration](Game-Integration#updating-treegen).
