# Troubleshooting

treegen prints the errors it expects as `error: <message>` on stderr and exits with code 1. Find your message below. Typer's usage errors, such as `Missing option '--species-dir'`, show a usage box and exit with code 2. Unexpected problems, such as a JSON syntax error or a crash inside Blender, show a Python traceback instead.

## Build arguments

| Message | Cause | Fix |
|---|---|---|
| `species folder not found: /…/Oak` | `--species-dir` doesn't exist. | Check the path. Relative paths are resolved from your current directory. |
| `species parameter file not found: /…/Oak/oak.json` | The JSON file isn't named after the folder in lower case. | Rename it, for example `Oak/Oak.json` to `Oak/oak.json`, or `Oak/example_broadleaf.json` to `Oak/oak.json`. |
| `species .blend not found for --from-blend: /…/Oak/Oak.blend` | No fresh build has been run yet. | Run `build` once without `--from-blend`. |
| `seed -1 must be within 0..2147483647` | The seed is out of range. | Use a non-negative 31-bit integer. |
| `Blender executable not set: pass --blender or set BLENDER_PATH` | Neither `--blender` nor `BLENDER_PATH` is set. | See [Installation](Installation#tell-treegen-where-blender-is). |
| `cannot start Blender /…/blender: <reason>` | The path doesn't exist, or isn't an executable (for example the macOS app bundle or a folder). | Point at the executable itself. macOS: `/Applications/Blender.app/Contents/MacOS/Blender`. Windows: `…\blender.exe`. |

## Report arguments

| Message | Cause | Fix |
|---|---|---|
| `[Errno 2] No such file or directory: 'oak.json'` | The `report` parameter file doesn't exist. | Check the path. Relative paths are resolved from your current directory. |
| `[Errno 13] Permission denied: 'oak.json'` | The file can't be read, or the path is a folder. | Pass a readable JSON file. |

## Species parameters

Errors name the exact field path:

| Message pattern | Example | Meaning |
|---|---|---|
| `<field>: missing` | `height: missing` | A required field is absent. |
| `<field>: must be a number` / `an object` / `a list` / `a string` / `true or false` | `trunk.radius: must be a number` | Wrong JSON type. Note that `true` is not a number, and `"1.0"` (a string) is not either. |
| `<field>: X is outside [min, max]` | `trunk.taper: 2.0 is outside [0.01, 1.0]` | Out of range. See [Species Parameters](Species-Parameters) for the limits. |
| `<field>: must be a whole number, is X` | `branch_levels[0].count: must be a whole number, is 12.5` | An integer field got a fraction. `12.0` is accepted. |
| `<field>: must be one of [2, 4], is X` | `leaf_cards.atlas_grid: must be one of [2, 4], is 3` | Only 2 × 2 or 4 × 4 atlases are supported. |
| `<field>: needs A to B entries, has N` | `lod_budgets: needs 4 to 4 entries, has 3` | Wrong list length. |
| `height.max: X is below min Y` | | Swap the values. |
| `trunk.stems: can't be used together with fork` | | Choose one. |
| `crown.profile[i]: height fractions must not decrease` | | Sort the profile by height. |
| `uv.branch_bark.u: X must be above Y` | | Use `[min, max]` with `max > min`. |

A JSON syntax error (a missing comma, a trailing comma, comments) gives a traceback that ends in `json.decoder.JSONDecodeError: … line L column C`. Strict JSON allows neither comments nor trailing commas.

## LOD budgets

```
error: LOD3 needs 32 triangles with every branch dropped (4 ring segments, 0.2 segments per metre); its budget is 10
```

Even the trunk alone (and its leaders or stems) is over that LOD's budget. The fixes:

- raise that entry in `lod_budgets`;
- use fewer stems, or no fork, because every leader is kept on every LOD;
- make the tree shorter, since tube rings scale with length.

### The report says `OVER BUDGET`

This isn't an error, and the command still succeeds. A row is over budget when:

- its card share is above 70 %, or
- its card area ratio (`x silh.`) is above its `card_area_budgets` entry.

The triangle count itself always fits, because the reducer guarantees it. See [LOD System](LOD-System).

### Low LODs have no leaves

See [LOD System › Cards vanish on low LODs](LOD-System#cards-vanish-on-low-lods).

## Blender

| Symptom | Cause | Fix |
|---|---|---|
| Blender exits at once with a Python traceback that mentions `BLENDER_EEVEE` | Blender is older than 5.0. | Install Blender 5.0 or newer. See [Installation](Installation#blender). |
| `AttributeError` on `surface_render_method` or `normals_split_custom_set_from_vertices` | Blender is too old. | As above. |
| `ModuleNotFoundError: No module named 'treegen'` inside Blender | `entry.py` was copied or moved out of the source tree. | Run it in place from `src/treegen/blender/entry.py`. It finds the package relative to its own location. |
| The build is slow | The billboard is rendered with EEVEE, four renders at 32 samples. Headless EEVEE needs a GPU or a working OpenGL/Vulkan driver. | Use a machine with a GPU. On headless Linux servers, make sure Blender can create a GPU context. |
| On Linux CI: `Unable to open a display` or EEVEE errors | No GPU context. | Run on a runner with a GPU, or run `report` only in CI (it needs no Blender). |

## Skeleton edits (`--from-blend`)

| Message | Fix |
|---|---|
| `collection Skeleton not found in the .blend` | Don't rename or delete the `Skeleton` collection. |
| `scene <name> has no treegen_seed property` | Restore the scene's custom property, or do a fresh build. |
| `Branch_NNNNN: has X points, expected Y; adding or removing points is not supported` | Undo the point additions or deletions. |
| `Branch_NNNNN: needs to be a curve with exactly one spline` | Undo joins or conversions. |
| `Skeleton: node indices are not 0..N` | A branch curve was deleted. Restore it. |
| `nodes[i].parent: P must be an earlier node` | A `treegen_parent` property was edited. Restore it. |

See [Editing in Blender](Editing-in-Blender).

## Round sheets

| Message | Fix |
|---|---|
| `images have different heights: A and B` | Render at the reference image's height. |
| `both images need colour channels` | Save greyscale images as RGB. |
| `unsupported PNG: bit depth 16, colour type 2, interlace 0` | Save as 8-bit, non-interlaced, RGB or RGBA. |
| `not a PNG file` / `missing IHDR chunk` / `missing IEND chunk` | The file is corrupt or isn't a PNG. |
| Nothing is written | No render file name matches a file in `Reference/`. Names are case-sensitive on Linux. |

## Results look wrong

| Symptom | Likely cause |
|---|---|
| The tree has a different shape on every build | A different `--seed` was used. Pin it. |
| Edits in `Oak.blend` are gone | `build` was run without `--from-blend`. |
| Edited branches float away from their parent | Each curve is read in world space. Move child curves together with their parent. |
| The billboard is flat green and brown | `Textures/T_Tree_<Species>_Bark_C.png` / `_Cards_C.png` are missing or misnamed. |
| Leaves look like solid rectangles | In the engine, the card material isn't alpha-masked, or `_Cards_C.png` has no alpha channel. |
| Leaves are only visible from one side | The card material isn't two-sided. |
| Normal maps look inverted in the engine | The engine expects OpenGL normals. treegen's normal maps use the DirectX convention, so flip the green channel. |
| Leaves bleed colours from neighbouring cells | Lower `uv.card` / `uv.card_width`, or pad your atlas cells. |
