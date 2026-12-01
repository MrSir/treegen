# Architecture

This page is for people who work on treegen itself. For using it, start at [Home](Home).

## Design goals

- **Pure core.** All generation logic is plain Python with no third-party dependencies. It runs in the Poetry environment (3.14), in Blender's bundled Python (3.11), and in Unreal's bundled Python.
- **Blender only at the edge.** Only the `blender/` package uses `bpy`, `mathutils` or `numpy`. Everything Blender does (mesh objects, rendering, FBX export) is a thin adapter around data the core produced. Each adapter receives `bpy`, `mathutils.Vector`, `numpy`, `tempfile` and its collaborators through its constructor, and only its `create_*` factory imports the real modules, inside the function. So every `treegen.blender` module imports without Blender, and the adapters are unit-tested with a mocked `bpy`.
- **Thin CLI.** The `cli/` package parses arguments and calls services. It holds no logic.
- **Deterministic.** The same file and seed always give the same tree.
- **Generic.** No game-specific numbers or paths. Generic constants live in `constants.py`, and species-specific numbers live in the game's species files.

## Layout

```
src/treegen/
  cli/
    app.py                  Typer app: build, report, round-sheet
  constants.py              every shared constant, defined once
  services/                 pure-Python core
    build/                  BuildRequest(+Validator), BlenderLauncher
    species/                SpeciesParameters dataclasses, reader/validator, SpeciesFolder paths
    geometry/               vector_math (tuple-based Vector3), Polyline
    skeleton/               BranchSkeleton/Branch/SkeletonNode, SkeletonBuilder, JSON (de)serialisation
    generation/             TreeGenerator: skeleton → cards → LODs → meshes
    meshing/                CardPlacer, CardMesher, CardScaler, TubeMesher, BillboardMesher, MeshPart, MeshMerger
    lod/                    LodSettings, TubeResolution, LodReducer, drop orders, card coverage
    review/                 LodReportFormatter, RoundSheetBuilder
    imaging/                PNG reader/writer, side-by-side, colour encoding, capture/texture composers
    atlas/                  AtlasLayout, atlas JSON writer, CardAtlasComposer
  blender/                  bpy adapters
    entry.py                script Blender runs; the only module that edits sys.path
    build_tree_command.py   orchestrates a build inside Blender
    skeleton_curves.py      skeleton ⇄ curve objects
    seed_store.py           seed ⇄ scene custom property
    mesh_builder.py         MeshPart(s) → bpy mesh object
    billboard_baker.py      billboard mesh + render passes
    bake_scene.py           temporary scene, ortho camera, EEVEE settings
    pass_materials.py       emission materials for colour / normal passes
    atlas_composer.py       stitches rendered views into one PNG (numpy)
    fbx_exporter.py         FBX export of one object
    lod_view_file.py        review .blend with textured materials
    textured_materials.py   Principled BSDF setup from texture files
    material_library.py     Bark / Cards / Billboard slot materials
    scene_collections.py    fresh named collections
    blend_file.py           reset / open / save .blend
examples/                   generic sample species
tests/
  constants.py              test-only constants
  conftest.py               keeps tests/blender out of normal pytest runs
  unit/treegen/             mirrors src/treegen
  integration/treegen/      mirrors src/treegen
  blender/                  headless-Blender smoke tests + run_blender_tests.py
```

## Dependency direction

```
cli ──► services ◄── blender
           │
           ▼
       constants
```

- `services/` imports only from `services/` and `constants`, never from `cli/` or `blender/`.
- `blender/` imports from `services/` and `constants`.
- `cli/` imports from `services/` and `constants`. It reaches Blender only by starting a separate process.

The one exception is `services/build/blender_launcher.py`. It imports the `treegen.blender` *package* only to locate `entry.py` on disk. It never imports `bpy`.

## Object design

The code follows a few consistent patterns:

- **Immutable data.** Parameters, skeletons, cards and meshes are frozen dataclasses with tuple fields.
- **Small classes with one job**, for example `CardShareLimit`, `TubeResolution`, `SideSilhouetteMeasure`.
- **Constructor injection.** Collaborators are passed into `__init__`, and a module-level `create_*()` factory wires the defaults:

  ```python
  def create_tree_generator() -> TreeGenerator:
      return TreeGenerator(SkeletonBuilder(), CardPlacer(), LodReducer(default_lod_settings()), TubeMesher(), CardMesher())
  ```

- **Protocols for strategies:** `BranchDropOrder` (thinnest-first, height-spread) and `PartAreaMeasure`.
- **Typed errors** that the CLI and `entry.py` turn into `error: …` and exit code 1: `SpeciesParameterError`, `BuildRequestError`, `BlenderLaunchError`, `LodBudgetError`, `SkeletonFormatError`, `PngReadError`, `SideBySideError`.

## Main data flow

```
SpeciesParameterReader.read_file(path) ──► SpeciesParameters
                                              │
TreeGenerator.generate(parameters, seed[, skeleton])
  SkeletonBuilder.build ──────────────────► BranchSkeleton (nodes)
  BranchSkeleton.branches() ──────────────► Branch[] (chains of nodes)
  CardPlacer.place(twigs) ────────────────► LeafCard[] (corners, normal, uvs, rank, cell)
  LodReducer.reduce ──────────────────────► LodSelection[4] (branch ids, cards, resolution)
  TubeMesher.mesh + CardMesher.mesh ──────► TreeMeshData[4] (bark MeshPart, cards MeshPart)
                                              │
  ┌───────────────────────────────────────────┴──────────────┐
  ▼                                                          ▼
LodReportFormatter (report)                     BuildTreeCommand (Blender)
                                                 MeshBuilder → bpy objects
                                                 BillboardBaker → mesh + PNGs
                                                 FbxExporter → .fbx
                                                 LodViewFile → _LODs.blend
```

`TreeGenerator.generate` takes an optional skeleton. That is how `--from-blend` reuses everything after skeleton generation.

## Skeleton representation

A `BranchSkeleton` is a flat tuple of `SkeletonNode(position, radius, parent, level, length_from_base)`. Branches are not stored. `BranchSkeleton.branches()` derives them by chaining each node to its parent as long as the level stays the same and the parent hasn't already been continued by another node. A branch's identifier is the index of its first node.

The skeleton can be serialised to and from JSON (`SkeletonWriter` and `SkeletonReader`):

```json
{"nodes": [
  {"position": [0.0, 0.0, 0.0], "radius": 0.448, "parent": -1, "level": 0, "length_from_base": 0.0},
  {"position": [0.003, 0.001, 0.25], "radius": 0.39, "parent": 0, "level": 0, "length_from_base": 0.25}
]}
```

`SkeletonReader` validates that each parent is an earlier node. A `-1` parent is only allowed for node 0 or for a trunk node at ground level (a stem). `SkeletonCurves` uses the reader when it loads curves from a `.blend`.

## Texture tooling (library only)

`services/imaging` and `services/atlas` contain pure-Python building blocks for authoring textures from rendered captures. They are tested, but **no CLI command uses them yet**:

| Class | Purpose |
|---|---|
| `CaptureImage`, `CaptureDownsampler` | Float pixel captures, box-filtered down by a supersample factor. |
| `TangentNormalEncoder` | Encodes world normals into tangent-space colours for a capture basis (green flipped, DirectX). |
| `BarkTextureComposer` | Turns colour, normal and roughness captures into 8-bit bark textures (colour converted to sRGB). |
| `BarkStripSplicer` | Squeezes a trunk texture into U `0..strip_start` and resamples a U span of a branch texture into the rest. It pairs with `uv.branch_bark`. |
| `AtlasLayout` | Grid of atlas cells (2 × 2 or 4 × 4) with UV rectangles and pixel-to-cell lookup. |
| `CardAtlasComposer` | Turns colour, normal and depth captures of leaf clusters into an RGBA card atlas plus a normal atlas. Empty pixels are filled with the cell's mean colour, which avoids dark fringes under mipmapping. It also counts the covered pixels on cell edges, to detect clusters that spill over cell borders. |
| `AtlasLayoutWriter` | Writes `cards_atlas.json`, describing the grid, the UV origin, the textures, and each cell's UV rectangle, source and base UV. |

Example `cards_atlas.json` written by `AtlasLayoutWriter`:

```json
{
  "grid": 2,
  "uv_origin": "bottom_left",
  "textures": {"colour": "T_Tree_Oak_Cards_C.png", "normal": "T_Tree_Oak_Cards_N.png"},
  "cells": [
    {"column": 0, "row": 0, "uv_min": [0.0, 0.0], "uv_max": [0.5, 0.5], "source": "leaf_cluster_a", "base_uv": [0.25, 0.0]}
  ]
}
```

`SpeciesFolder.cards_atlas_path` points at `Textures/cards_atlas.json` for this purpose.

## Why the PNG codec is home-grown

`services/imaging/png_reader.py` and `png_writer.py` implement just enough of PNG (8-bit grey, RGB or RGBA, all five filter types on read, no interlacing) with `zlib` and `struct`. The core must run unchanged in Blender's and Unreal's Pythons, where installing Pillow is awkward or impossible.

## Python version constraints

| Environment | Python  | What runs there |
|---|---------|---|
| Poetry | 3.14    | `cli/`, `services/`, tests |
| Blender | 3.13.13 | `blender/`, `services/` |
| Unreal | 3.11.8  | `services/` (for engine-side tooling) |

All code in `services/` and `blender/` therefore stays **3.11-compatible**: no `type X = …` statements and no PEP 695 generics. ruff and mypy target 3.11 to enforce this.

## Extending treegen

### Adding a species parameter

1. Add the field to the right dataclass in `services/species/species_parameters.py`. Give it a default if it is optional.
2. Add its limits as a constant in `constants.py`.
3. Read and validate it in `SpeciesParameterReader`.
4. Use it in the generator.
5. Document it in [Species Parameters](Species-Parameters).
6. Add tests, in a separate session, as the [Development](Development) rules require.

### Adding an output

Add a `blender/` adapter class that takes `bpy` (and any other Blender module) and its collaborators in its constructor, with a `create_*` factory that imports the real modules inside the function. Wire it in `create_build_tree_command()` and call it from `BuildTreeCommand.run`. Keep any computation that doesn't need `bpy` in `services/`. Unit-test the adapter with a mocked `bpy`; don't add a test to the `tests/blender/` smoke layer for it.
