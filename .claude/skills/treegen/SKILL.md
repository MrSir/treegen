---
name: treegen
description: treegen low-poly tree generator. Use when building, changing or inspecting a treegen tree or species parameter file, or when changing or testing treegen itself.
---

# treegen

treegen turns a species parameter file into four LOD meshes and a billboard, exported as FBX through headless Blender. The full manual is the [wiki](../../../wiki/Home.md); this skill is the working loop and the rules the wiki does not state. Paths to a game's species folders and Blender always arrive as arguments: read the calling project's own skill or docs for them.

## Species folder

One folder per species, named `<Species>/`, holding `<species>.json` (the folder name in lower case), `Textures/`, `Reference/`, and the build outputs `<Species>.blend`, `<Species>_LODs.blend` and `Export/`. Layout and naming: [Species Folder](../../../wiki/Species-Folder.md). Every field: [Species Parameters](../../../wiki/Species-Parameters.md). Starting points for new species: [Species Recipes](../../../wiki/Species-Recipes.md).

**The JSON is the source of truth.** Every shape change goes into the parameter file. `<Species>.blend` holds only skeleton touch-ups the parameters cannot express, and `<Species>_LODs.blend` is a view file the build never reads, so edits there are lost.

## Commands

From the treegen folder run `poetry run treegen <command>`. From another folder (a game repo holding treegen as a submodule) use `poetry -P <treegen folder> run treegen <command>`, which keeps relative paths working; `-C` changes the working directory and breaks them.

- `report <species.json> [--seed N]`: the LOD triangle counts, card share and budget status, without Blender, in about a second. Tune parameters and budgets here before building. `OVER BUDGET` is advice; the exit code stays 0.
- `build --species-dir <folder> [--blender <exe>] [--seed N] [--from-blend]`: writes the FBX files, the billboard textures, `<Species>.blend` and `<Species>_LODs.blend`. `--blender` falls back to `BLENDER_PATH`.
- `round-sheet --species-dir <folder> --renders <folder> --out <folder>`: pairs each render with the same-named image in `Reference/`, reference on the left.
- `silhouette-score --species-dir <folder> --renders <folder>`: the IoU of each `*_mask.png` in `Reference/` with the same-named mask in the renders folder, one line per view.

Use the same seed for `report` and `build`. Options, outputs and error messages: [CLI Reference](../../../wiki/CLI-Reference.md), [Troubleshooting](../../../wiki/Troubleshooting.md).

## Hand edits and `--from-blend`

A build without `--from-blend` overwrites `<Species>.blend`, hand edits included. After touching up skeleton curves, always rebuild with `--from-blend`; it ignores `--seed` and every skeleton-shaping parameter. Record each touch-up, because the JSON can no longer reproduce the tree. What may be edited: [Editing in Blender](../../../wiki/Editing-in-Blender.md).

## Look rounds

Changing how a tree looks is a loop, repeated until the developer signs it off:

1. Change the JSON, then `report` until every LOD is within budget.
2. `build`.
3. Render the tree from the same cameras and distances as the reference images, with the same file names.
4. `round-sheet` the renders against `Reference/` and show the sheets to the developer. If `Reference/` holds masks, run `silhouette-score` too.

Judge mid and far distances first: most trees are drawn there, from the low LODs. How reduction trades branches against cards: [LOD System](../../../wiki/LOD-System.md). Reference image requirements: [Reference Review](../../../wiki/Reference-Review.md).

## The gnarl rule

Every tree has natural curvature and visible gnarl; no branch is straight. Straight trees have been rejected on sight.

- Set both `curve` and `wander` on every `branch_levels` entry.
- Set `wander` on the trunk, and `curve` too unless the species grows a straight leader (a conifer).
- `curve` (a steady bend, degrees per metre) is what reads as natural. High-frequency `wander` alone is smoothed away by the LOD tube resampling (about 1.5 rings per metre at LOD0).
- Before a look round, check the bare branches in a Blender view of the build.

## Changing treegen itself

Follow [`CLAUDE.md`](../../../CLAUDE.md) in this repo: code and test rules, constants defined once in `src/treegen/constants.py`, generic values only, no game data and no game paths. Never change git state; the developer commits here, then updates the submodule pointer in the game repo. Architecture: [How It Works](../../../wiki/How-It-Works.md), [Architecture](../../../wiki/Architecture.md).

## Tests

- `poetry run pytest tests` runs the unit and integration tests without Blender. On Windows add `--basetemp <private folder>` if pytest cannot use its default temp folder.
- `poetry run ruff check`, `poetry run ruff format --check` and `poetry run mypy src tests` must pass.
- The Blender smoke layer in `tests/blender/` runs only inside Blender: install pytest for Blender's Python into a folder, then run `<blender> -b --factory-startup --python-exit-code 1 --python tests/blender/run_blender_tests.py -- --site-packages <folder>`. Any `DeprecationWarning` fails it. Details: [README](../../../README.md#tests).
