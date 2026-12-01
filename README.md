# treegen

![unit](https://img.shields.io/codecov/c/github/MrSir/treegen?token=0XDAFYJDAI&flag=unit&label=unit)
![integration](https://img.shields.io/codecov/c/github/MrSir/treegen?token=0XDAFYJDAI&flag=integration&label=integration)

Generates low-poly trees from a species parameter file: trunk and branch tubes, leaf cards, four LODs within triangle budgets, and a billboard. Exports FBX through headless Blender. 

Agents: load the treegen skill in [`.claude/skills/treegen/SKILL.md`](.claude/skills/treegen/SKILL.md).

## Install
Python 3.14 and Poetry:

```
poetry install
```

Building meshes also needs Blender 5.0 or later. Pass its executable with `--blender` or set `BLENDER_PATH`.

## Commands
```
poetry run treegen build --species-dir <folder> [--blender <blender executable>] [--seed N] [--from-blend]
poetry run treegen report <species.json> [--seed N]
poetry run treegen round-sheet --species-dir <folder> --renders <folder> --out <folder>
```

- `build` generates the tree and writes the FBX files, the species `.blend` and a LOD view file. `--blender` falls back to `BLENDER_PATH`. `--seed` defaults to 1. `--from-blend` rebuilds from the skeleton curves saved in the species `.blend` instead of generating a new one.
- `report` prints each LOD's triangle counts, card share and budget status, without Blender.
- `round-sheet` puts each render next to the matching reference render.

Errors print `error: <message>` and exit with 1: an invalid parameter file, a missing species folder or parameter file for `build`, a seed out of range, an unset or unstartable Blender. Typer's own usage errors (a missing or unknown option) exit with 2. `build` otherwise returns Blender's exit code.

Example:

```
mkdir -p ~/Trees/Example_broadleaf
cp examples/example_broadleaf.json ~/Trees/Example_broadleaf/
poetry run treegen report examples/example_broadleaf.json
poetry run treegen build --species-dir ~/Trees/Example_broadleaf --blender /path/to/blender
```

## Species folder
```
<Species>/
  <species>.json      parameters, e.g. examples/example_broadleaf.json
  <Species>.blend     written by build, read by --from-blend
  <Species>_LODs.blend  LOD view file written by build
  Textures/           source textures
  Reference/          reference renders, used by round-sheet
  Export/             FBX and billboard textures written by build
```

The parameter file is the folder name in lower case plus `.json`. Every field is described in the wiki's Species Parameters page.

## Layout
```
src/treegen/
  cli/app.py          Typer CLI: build, report, round-sheet
  constants.py        shared constants
  services/<name>/    pure-Python core: geometry, species, skeleton, meshing, lod, generation, imaging, atlas, review, build
  blender/            Blender adapters; entry.py is the script Blender runs
```

The Blender adapters take `bpy`, `mathutils.Vector`, `numpy`, `tempfile` and their collaborators through their constructors. Their `create_*` factories import the real modules, so every module imports without Blender.

The Poetry environment is Python 3.14. The code stays Python 3.11 compatible because it also runs in Blender's and Unreal's bundled Pythons.

## Checks
```
poetry run ruff check
poetry run ruff format --check
poetry run mypy src tests
```

## Tests
```
poetry run pytest tests
```

`tests/unit/treegen/` and `tests/integration/treegen/` mirror `src/treegen/`. The Blender adapters are unit-tested here too, with a mocked `bpy`, so the run needs no Blender. On Windows, add `--basetemp <private folder>` if pytest cannot use its default temp folder.

`tests/blender/` is a small smoke layer of headless-Blender tests (end-to-end build, `--from-blend` round trips, FBX export, billboard bake, LOD view file). Normal pytest runs skip it. Run it inside Blender, with pytest installed for Blender's Python into a folder of your choice:

```
<blender python> -m pip install --target <folder> pytest
<blender> -b --factory-startup --python-exit-code 1 --python tests/blender/run_blender_tests.py -- --site-packages <folder> [--basetemp <folder>] [--junitxml <file>]
```

Any `DeprecationWarning` fails the run.
