# How It Works

This page follows one `treegen build` from the command line to the FBX files. The [LOD System](LOD-System) and [Output Assets](Output-Assets) pages go deeper into the last stages.

```
treegen build (Poetry env, Python 3.14.10)
 │  check arguments (BuildRequestValidator)
 │  start Blender: -b --factory-startup --python blender/entry.py -- …
 ▼
blender/entry.py (Blender's Python 3.13.13)
 │  add src/ to sys.path, check arguments again
 ▼
BuildTreeCommand.run
 ├─ 1. read species parameters ............ services/species
 ├─ 2. skeleton: generate or read .blend .. services/skeleton, blender/skeleton_curves
 ├─ 3. place leaf cards ................... services/meshing/card_placer
 ├─ 4. reduce to four LODs ................ services/lod
 ├─ 5. mesh tubes and cards ............... services/meshing
 ├─ 6. build Blender mesh objects ......... blender/mesh_builder
 ├─ 7. bake billboard ..................... blender/billboard_baker
 ├─ 8. export FBX ......................... blender/fbx_exporter
 └─ 9. save LOD view file ................. blender/lod_view_file
```

Steps 1–5 are pure Python in `services/` and don't depend on Blender. `treegen report` runs exactly those steps. Steps 6–9 use Blender's API (`bpy`).

## 0. Launch

`treegen build` runs in the Poetry environment. It validates the request first, so that a typo fails in a fraction of a second instead of after Blender starts. It then runs:

```
<blender> -b --factory-startup --python-exit-code 1 --python <repo>/src/treegen/blender/entry.py -- --species-dir <abs path> --seed <N> [--from-blend]
```

- `-b`: run without a window.
- `--factory-startup`: ignore user preferences and add-ons. The result doesn't depend on how Blender is set up on the machine.
- `--python-exit-code 1`: a Python exception makes Blender exit with code 1.
- Everything after `--` is passed to treegen's script.

The executable comes from `--blender` or `BLENDER_PATH`. If neither is set, or the executable can't be started, `treegen build` prints `error: …` and exits with 1 without running anything.

`entry.py` puts `src/` at the front of `sys.path`, because Blender's Python can't see the Poetry environment. It then validates the arguments again and runs the build command. Known errors (bad parameters, a budget that can't be met, a broken skeleton in the `.blend`) are printed as `error: …` and give exit code 1.

## 1. Read the parameters

`SpeciesParameterReader` turns the JSON file into immutable dataclasses (`SpeciesParameters`, `TrunkParameters`, `BranchLevelParameters`, …). Every number is range-checked. Errors name the exact field, for example `branch_levels[1].angle: 200.0 is outside [0.0, 180.0]`.

## 2. Grow the skeleton

The skeleton is a flat list of **nodes**. Each node has a position, a radius, the index of its parent node, a branch level, and its distance from the tree base along the branch path. A **branch** is a chain of nodes on the same level.

`SkeletonBuilder` grows the skeleton with `random.Random(seed)`:

1. **Height.** A random height between `height.min` and `height.max`.
2. **Leaders.**
   - *Single trunk:* it grows upwards with a random lean of up to 3°.
   - *Fork:* the trunk kinks by half the fork angle at `fork.at`. A second leader grows from the same node, kinked the other way, with `radius_ratio` applied above the fork.
   - *Stems:* `count` trunks start on a circle of radius `spacing`, splay outwards, and curve back up by `upturn`.
3. **Growth.** Every branch, the trunk included, is grown in steps of about 0.25 m. At each step the heading is:
   - kinked, at the fork node only;
   - curled by `curve` degrees per metre around a fixed random axis;
   - pulled down by `gravity_bend` per metre (up, if negative);
   - deflected by `wander`: a random sideways push per metre that keeps 80 % of the previous push, so the branch meanders smoothly instead of zig-zagging.
4. **Radius.**
   - *Trunk:* the radius tapers linearly to `taper` × `radius`. Near the ground it is multiplied by a flare that eases from `flare` down to 1 over the bottom 8 %.
   - *Branches:* the radius starts at `radius_ratio` × the parent's radius at the attachment point and tapers to 25 % at the tip.
5. **Branch levels.** For each level in turn, every branch of the previous level gets `count` children:
   - **Where.** Children are spread evenly between `start` and 97 % of the parent's length, each shifted by up to ±40 % of the spacing.
   - **Direction.** Each child is rotated around the parent by `twist` × its index (± `twist_jitter`), then tilted away from the parent by `angle` (± `angle_jitter`). For stems with `outward_arc`, the first-level children are aimed into an arc that faces away from the clump.
   - **Length.** `length_ratio` × the parent's length × (1 ± `length_jitter`), then × the crown width at that height (level 1 only), then × `bare.length` if the child starts below `bare.below`. Children shorter than 5 cm are skipped.
6. **Fit.** The whole skeleton is scaled so that its highest point is exactly the chosen height.

With `--from-blend`, this stage is skipped. The skeleton is read back from the curves in `<Species>.blend`. See [Editing in Blender](Editing-in-Blender).

On a fresh build, the skeleton is written into `<Species>.blend` as one curve object per branch, and the seed is stored on the scene.

## 3. Place the leaf cards

`CardPlacer` uses a second random stream, `Random(seed XOR 0x5EED)`. That way the cards don't change when only the cards' parameters change.

- Cards go only on **twigs**: branches of the last level that are not bare.
- Each twig gets `round(length × per_metre)` cards, at least one, spread along it with jitter.
- Each card:
  - is anchored at the midpoint of its bottom edge;
  - is rolled to a random angle around the twig;
  - is tilted `tilt` ± 15° away from the twig direction;
  - is scaled by ±20 %;
  - picks a random atlas cell and a random **rank** between 0 and 1.
- With `hang`, the card is flipped where needed so that its tip points down.

The rank decides which cards survive on lower LODs. A card with rank 0.2 appears on every LOD, and one with rank 0.9 only on LOD0.

## 4. Reduce to four LODs

`LodReducer` decides, for each LOD in turn, which branches and cards to keep so that the LOD fits its triangle budget. In short:

- Each LOD has a fixed tube resolution and card density.
- Branches are dropped in a set order (thinnest first, or spread over the height), each together with everything that grows from it.
- A binary search finds the fewest drops that fit the budget.
- Cards may use at most 70 % of a LOD's triangles.
- Each LOD starts from what the previous LOD kept, so a branch dropped on LOD1 never comes back on LOD2.

The full details are in [LOD System](LOD-System).

## 5. Mesh tubes and cards

`TubeMesher` turns each kept branch into an open tube (no end caps):

- Rings are placed evenly along the branch. The ring count is `ceil(length × segments_per_metre)`, at least 1 span.
- Each ring has `ring_segments` sides. Thin branches get fewer: the count scales with the square root of the radius relative to the trunk base, and never drops below 3.
- Rings are oriented with parallel-transport frames, so tubes don't twist as they bend.
- Normals point straight out from the tube axis. The tubes shade smoothly.
- UVs: U wraps around the tube, `bark_around` times, or once into the `branch_bark` strip. V is the distance from the tree base × `bark_along`.

`CardMesher` turns each card into a quad (two triangles) with:

- UVs inside its atlas cell, inset by `uv.card` and `uv.card_width`;
- one shared normal for all four corners;
- a **wind weight**: 0 at the two bottom corners and 1 at the two top corners. Bark vertices get 0.

`CardScaler` applies `leaf_cards.lod_scales`, scaling each card around its anchor.

The result for each LOD is a `TreeMeshData` with two parts, `bark` and `cards`.

## 6. Build Blender mesh objects

`MeshBuilder` merges the two parts into one Blender mesh per LOD:

- **Material slots:** `Bark` (slot 0) and `Cards` (slot 1). Each triangle is assigned to its slot.
- **UV map:** `UVMap`.
- **Vertex colours:** a `WindWeight` byte colour attribute. Its RGB channels hold the wind weight.
- **Normals:** smooth shading with custom split normals from the generator, so cards stay flat-lit and tubes stay round.

The objects are named `SM_Tree_<Species>_LOD<n>` and live in collections `LOD0` to `LOD3`.

## 7. Bake the billboard

`BillboardBaker` measures LOD0 (base, height and radius around the trunk axis) and builds a three-fin billboard mesh. It then renders LOD0 with EEVEE, using an orthographic camera, from the front and from the side, twice:

| Pass | Materials | Background | Output |
|---|---|---|---|
| Colour | Unlit `_C` textures (or flat preview colours), card alpha as a cut-out | Transparent | `T_Tree_<Species>_Billboard_C.png` (RGBA) |
| Normal | Camera-space normals encoded as colour, card alpha as a cut-out | Flat normal (0.5, 0.5, 1) | `T_Tree_<Species>_Billboard_N.png` |

Each view is rendered 512 × 1024, and the two views are placed side by side into a 1024 × 1024 texture. See [Output Assets](Output-Assets#billboard).

The temporary bake scene, camera, world and pass materials are removed afterwards.

## 8. Export FBX

`FbxExporter` selects one object at a time and exports it with Blender's bundled FBX exporter: meshes only, selection only, texture paths stripped. Five files are written to `Export/`.

## 9. Save the LOD view file

`LodViewFile` prepares the scene for review and saves it as `<Species>_LODs.blend`:

1. It spaces the LODs 15 m apart along X.
2. It gives the `Bark` and `Cards` materials real textures from `Textures/`, if they exist.
3. It hides the `Skeleton` and `Billboard` collections.
4. It makes image paths relative.

It then moves the LODs back to the origin.

On a fresh build, the meshes and textures are not saved into `<Species>.blend`. That file was saved earlier, in stage 2, with only the skeleton and the seed.
