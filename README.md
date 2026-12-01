# treegen

![unit](https://img.shields.io/codecov/c/github/MrSir/treegen?token=0XDAFYJDAI&flag=unit&label=unit)
![integration](https://img.shields.io/codecov/c/github/MrSir/treegen?token=0XDAFYJDAI&flag=integration&label=integration)

Generates low-poly trees from a species parameter file: trunk and branch tubes, leaf cards, four LODs within triangle budgets, and a billboard. Exports FBX through headless Blender. 

## Install
Python 3.14 and Poetry:

```
poetry install
```

Building meshes also needs Blender 5.0 or later. Pass its executable with `--blender` or set `BLENDER_PATH`.

## Commands
```
poetry run treegen build --species-dir <folder> [--seed N] [--from-blend] --blender <blender executable>
poetry run treegen report <species.json> [--seed N]
poetry run treegen round-sheet --species-dir <folder> --renders <folder> --out <folder>
```

- `build` generates the tree and writes the FBX files, the species `.blend` and a LOD view file. `--from-blend` rebuilds from the skeleton curves saved in the species `.blend` instead of generating a new one.
- `report` prints each LOD's triangle counts, card share and budget status, without Blender.
- `round-sheet` puts each render next to the matching reference render.

## Species folder
```
<Species>/
  <species>.json      parameters, e.g. examples/example_broadleaf.json
  <Species>.blend     written by build, read by --from-blend
  Textures/           source textures and cards_atlas.json
  Reference/          reference renders, used by round-sheet
  Export/             FBX and billboard textures written by build
```

## Tests
```
poetry run pytest tests
```

The Blender adapters in `src/treegen/blender/` are unit-tested here too, with a mocked `bpy`, so the run needs no Blender.
