# Installation

treegen has two parts with different requirements:

- **The CLI and the generator core** run in a Poetry-managed Python 3.14 environment.
- **The build step** runs inside Blender's own bundled Python. treegen starts Blender for you in headless (background) mode.

`treegen report` and `treegen round-sheet` only need the first part. `treegen build` needs both.

## Requirements

| Requirement | Version | Notes |
|---|---|---|
| Python | `>=3.14.10,<3.15` | Set in `pyproject.toml`. |
| Poetry | 2.x | CI uses 2.3.3. The examples here use 2.4. |
| Blender | 5.0 or newer | Only for `treegen build`. |
| OS | macOS, Linux, Windows | Anything that runs Python 3.14 and Blender. |

### Runtime Python packages

| Package | Why |
|---|---|
| `typer` | The command-line interface (`treegen` command). |

That is the only runtime dependency. The generator core (`src/treegen/services/`) uses the standard library only. It even reads and writes PNG files with its own small codec, so that it can also run inside Blender's and Unreal's bundled Pythons.

### Development packages

Poetry installs these too, in the `dev` group: `ruff`, `mypy`, `pytest`, `pytest-cov`, `pytest-mock`. See [Development](Development).

## 1. Install Python 3.14 and Poetry

Install Python 3.14 any way you like, for example with [pyenv](https://github.com/pyenv/pyenv) or from python.org. Then install Poetry:

```bash
pipx install poetry
poetry --version
```

## 2. Install treegen

```bash
git clone <treegen repository url> treegen
cd treegen
poetry install
```

`poetry.toml` sets `virtualenvs.in-project = true`, so the environment is created in `./.venv`.

If Poetry picks the wrong interpreter, point it at Python 3.14 first:

```bash
poetry env use python3.14
poetry install
```

Check that it works. `report` needs no Blender:

```bash
poetry run treegen report examples/example_broadleaf.json
```

```
example_broadleaf, height 16.81 m, 373 branches, crown side silhouette 75.1 m2
LOD    triangles   budget    bark   cards  card share  branches   card m2  x silh.  budget  status
LOD0        8954    12000    4738    4216      47.1%        373     703.0    9.36x       -  within budget
LOD1        5898     6000    2932    2966      50.3%        373     494.7    6.59x       -  within budget
LOD2        2994     3000    1720    1274      42.6%        261     211.9    2.82x       -  within budget
LOD3        1494     1500    1070     424      28.4%        170      69.6    0.93x       -  within budget
```

## 3. Install Blender

Download Blender from [blender.org](https://www.blender.org/download/). You don't need to install any add-ons. treegen starts Blender with `--factory-startup`, which turns on the bundled FBX exporter and ignores your personal preferences and add-ons.

### Blender

treegen needs **Blender 5.0 or newer**. The billboard bake selects the render engine by the id `BLENDER_EEVEE`. Blender 5.0 introduced that id. Blender 4.2 to 4.5 call the same engine `BLENDER_EEVEE_NEXT`, so the bake fails on those versions. The build also uses other recent Blender API calls: `Material.surface_render_method`, and custom split normals that don't need auto smooth. It doesn't use `Material.use_nodes`, which is deprecated in 5.0 and removed in 6.0.

Blender's bundled Python (3.13.13) runs treegen's code directly from the source tree. treegen adds its own `src/` folder to Blender's `sys.path`, so you don't need to install anything into Blender's Python. Blender already ships with NumPy, which the build uses to compose the billboard textures.

### Tell treegen where Blender is

Pass the executable on every call:

```bash
poetry run treegen build --species-dir ~/Trees/Oak --blender /Applications/Blender.app/Contents/MacOS/Blender
```

Or set `BLENDER_PATH` once:

```bash
# macOS
export BLENDER_PATH=/Applications/Blender.app/Contents/MacOS/Blender

# Linux
export BLENDER_PATH=/opt/blender/blender

# Windows (PowerShell)
$env:BLENDER_PATH = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
```

`--blender` takes priority over `BLENDER_PATH` when you give both. With neither, `build` stops with `error: Blender executable not set: pass --blender or set BLENDER_PATH` and exit code 1.

## 4. Verify a full build

Create a species folder from the bundled example. The parameter file must be named after the folder, in lower case (see [Species Folder](Species-Folder)):

```bash
mkdir -p ~/Trees/Example_broadleaf
cp examples/example_broadleaf.json ~/Trees/Example_broadleaf/
poetry run treegen build --species-dir ~/Trees/Example_broadleaf
```

You should see one line per exported asset, then the LOD view file:

```
treegen: SM_Tree_Example_broadleaf_LOD0 8954 triangles -> …/Export/SM_Tree_Example_broadleaf_LOD0.fbx (… bytes)
…
treegen: SM_Tree_Example_broadleaf_Billboard 18 triangles -> …/Export/SM_Tree_Example_broadleaf_Billboard.fbx (… bytes)
treegen: LOD view -> …/Example_broadleaf_LODs.blend
```

Next: [Quick Start](Quick-Start).
