# CLI Reference

treegen installs one command, `treegen`, with four subcommands. Run it through Poetry from the treegen folder:

```bash
poetry run treegen --help
poetry run treegen <command> --help
```

From another folder, for example a game repository that holds treegen as a submodule, use Poetry's `-P` (`--project`) option:

```bash
poetry -P tools/treegen run treegen report Trees/Oak/oak.json
```

`-P` keeps your current directory, so relative paths work as typed. Don't use `-C` (`--directory`) here: it also changes the working directory to the treegen folder, and relative paths then point inside it.

All commands exit with `0` on success and `1` on error. Errors are printed to stderr as `error: <message>`. See [Troubleshooting](Troubleshooting) for the messages. Typer's own usage errors, such as a missing required option or an unknown option, print a usage box instead and exit with `2`.

---

## `treegen build`

Generates the tree and writes every asset, using headless Blender.

```
treegen build --species-dir <folder> [--blender <executable>] [--seed N] [--from-blend]
```

| Option | Required | Default | Description |
|---|---|---|---|
| `--species-dir PATH` | yes | | Species folder. It must contain `<folder name in lower case>.json`. |
| `--blender PATH` | see description | `$BLENDER_PATH` | Blender 5.0+ executable. Optional on the command line, but the build fails with `error: Blender executable not set: …` when neither `--blender` nor `BLENDER_PATH` gives one. |
| `--seed INT` | no | `1` | Random seed for the tree shape and card placement. Must be within `0..2147483647`. Ignored with `--from-blend`. |
| `--from-blend` / `--no-from-blend` | no | `--no-from-blend` | Rebuild from the skeleton curves and seed saved in `<Species>.blend` instead of generating a new skeleton. |

### What it does

1. Checks the arguments in the Poetry environment: the folder exists, the parameter file exists, the `.blend` exists if you passed `--from-blend`, and the seed is in range. A failed check prints `error: …` and exits with `1` before Blender starts.
2. Starts Blender. If no executable is set, or it can't be started (wrong path, not an executable), it prints `error: …` and exits with `1`:
   ```
   <blender> -b --factory-startup --python-exit-code 1 --python <treegen>/src/treegen/blender/entry.py -- --species-dir <abs folder> --seed N [--from-blend]
   ```
3. Inside Blender, it reads the parameters, generates (or reads) the skeleton, builds the four LOD meshes, bakes the billboard, exports the FBX files and saves the LOD view file. See [How It Works](How-It-Works).

The exit code is Blender's exit code. `--python-exit-code 1` makes Blender return `1` if the script raises an exception.

### Files written

| File | When |
|---|---|
| `<Species>.blend` | Overwritten on every build without `--from-blend`. |
| `<Species>_LODs.blend` | Every build. |
| `Export/SM_Tree_<Species>_LOD0..3.fbx` | Every build. |
| `Export/SM_Tree_<Species>_Billboard.fbx` | Every build. |
| `Export/T_Tree_<Species>_Billboard_C.png`, `_N.png` | Every build. |

> **Warning:** A build without `--from-blend` replaces `<Species>.blend`, including any hand edits to its skeleton curves. Use `--from-blend` after you have edited it.

### Examples

```bash
# Default seed
poetry run treegen build --species-dir ~/Trees/Oak

# A specific seed, with an explicit Blender
poetry run treegen build --species-dir ~/Trees/Oak --seed 42 --blender /opt/blender/blender

# Rebuild from the hand-edited skeleton in Oak.blend
poetry run treegen build --species-dir ~/Trees/Oak --from-blend
```

Example output:

```
treegen: SM_Tree_Oak_LOD0 9880 triangles -> /home/me/Trees/Oak/Export/SM_Tree_Oak_LOD0.fbx (… bytes)
treegen: SM_Tree_Oak_LOD1 5994 triangles -> /home/me/Trees/Oak/Export/SM_Tree_Oak_LOD1.fbx (… bytes)
treegen: SM_Tree_Oak_LOD2 2996 triangles -> /home/me/Trees/Oak/Export/SM_Tree_Oak_LOD2.fbx (… bytes)
treegen: SM_Tree_Oak_LOD3 1490 triangles -> /home/me/Trees/Oak/Export/SM_Tree_Oak_LOD3.fbx (… bytes)
treegen: SM_Tree_Oak_Billboard 18 triangles -> /home/me/Trees/Oak/Export/SM_Tree_Oak_Billboard.fbx (… bytes)
treegen: LOD view -> /home/me/Trees/Oak/Oak_LODs.blend
```

Blender's own log lines are printed between these lines.

---

## `treegen report`

Runs the generator without Blender and prints a table with each LOD's triangle counts, card share and budget status.

```
treegen report <species.json> [--seed N]
```

| Argument / option | Required | Default | Description |
|---|---|---|---|
| `SPECIES` | yes | | Path to a species parameter JSON file. It doesn't need to be inside a species folder. |
| `--seed INT` | no | `1` | Random seed. Use the same seed you'll pass to `build`. |

`report` generates exactly the same geometry that `build` would for the same file and seed. That makes it the fast way to tune parameters and budgets.

```bash
poetry run treegen report examples/example_broadleaf.json --seed 7
```

```
example_broadleaf, height 17.94 m, 373 branches, crown side silhouette 78.6 m2
LOD    triangles   budget    bark   cards  card share  branches   card m2  x silh.  budget  status
LOD0        9754    12000    5150    4604      47.2%        373     771.2    9.81x       -  within budget
LOD1        5984     6000    2902    3082      51.5%        354     516.7    6.57x       -  within budget
LOD2        2994     3000    1666    1328      44.4%        246     222.9    2.84x       -  within budget
LOD3        1500     1500    1046     454      30.3%        165      75.7    0.96x       -  within budget
```

The columns are explained in [LOD System](LOD-System#reading-the-report).

`report` exits with `0` even when a row says `OVER BUDGET`. That status is advice. It exits with `1` only when the parameter file is invalid, or when a LOD can't fit its budget even with every branch dropped.

---

## `treegen round-sheet`

Puts each of your renders next to the matching reference render, for visual comparison.

```
treegen round-sheet --species-dir <folder> --renders <folder> --out <folder>
```

| Option | Required | Description |
|---|---|---|
| `--species-dir PATH` | yes | Species folder. Reference images are read from its `Reference/` subfolder. |
| `--renders PATH` | yes | Folder of PNG renders, named like the reference images. |
| `--out PATH` | yes | Folder for the side-by-side PNGs. It is created if missing. |

For every `<renders>/<view>.png` that has a matching `<species-dir>/Reference/<view>.png`, it writes `<out>/<view>.png`, with the reference on the left and the render on the right. Renders without a matching reference are skipped. It prints one `wrote <path>` line per sheet.

```bash
poetry run treegen round-sheet --species-dir ~/Trees/Oak --renders ~/renders/oak --out ~/renders/oak_sheets
```

```
wrote /home/me/renders/oak_sheets/front.png
wrote /home/me/renders/oak_sheets/side.png
```

See [Reference Review](Reference-Review) for the image requirements.

---

## `treegen silhouette-score`

Scores how well each render's silhouette matches the reference's.

```
treegen silhouette-score --species-dir <folder> --renders <folder>
```

| Option | Required | Description |
|---|---|---|
| `--species-dir PATH` | yes | Species folder. Reference masks are the `*_mask.png` files in its `Reference/` subfolder. |
| `--renders PATH` | yes | Folder of masks named like the reference masks. |

For every reference mask, in alphabetical order, it prints the intersection over union (IoU) of the two silhouettes, 0 to 1, with three decimals. A pixel is covered when its first channel is below 128. It reports only; there is no pass threshold.

```bash
poetry run treegen silhouette-score --species-dir ~/Trees/Oak --renders ~/renders/oak
```

```
structure_front IoU 0.812
structure_side IoU 0.794
structure_top IoU 0.655
```

It exits with `1` when `Reference/` has no mask, a render mask is missing, the two masks differ in size, or both are empty.

---

## Environment variables

| Variable | Used by | Meaning |
|---|---|---|
| `BLENDER_PATH` | `build` | Blender executable, used when `--blender` is not given. |
