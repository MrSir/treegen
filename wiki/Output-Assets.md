# Output Assets

A build writes everything into the species folder:

```
<Species>/
  <Species>.blend
  <Species>_LODs.blend
  Export/
    SM_Tree_<Species>_LOD0.fbx
    SM_Tree_<Species>_LOD1.fbx
    SM_Tree_<Species>_LOD2.fbx
    SM_Tree_<Species>_LOD3.fbx
    SM_Tree_<Species>_Billboard.fbx
    T_Tree_<Species>_Billboard_C.png
    T_Tree_<Species>_Billboard_N.png
```

## LOD meshes

`SM_Tree_<Species>_LOD<n>.fbx`, one mesh object per file, named like the file.

| Property | Value |
|---|---|
| Units | Metres. The tree base is at the origin and Z is up (Blender convention). The FBX exporter converts the axes for the target application. |
| Geometry | Triangles only. Bark tubes are open (no caps). Each card is a single-sided quad. |
| Material slots | `0: Bark`, `1: Cards`. |
| UV channels | One: `UVMap`. |
| Normals | Custom split normals. Tubes are smooth and round, and each card is flat. |
| Vertex colour | `WindWeight`. RGB = wind weight, A = 1. |
| Textures | None embedded or referenced. Assign them in your engine. |

### Materials

The FBX carries only the material slot names. In your engine:

- **Bark:** an opaque material using `T_Tree_<Species>_Bark_C/N/R`.
- **Cards:** a **two-sided**, **alpha-masked** material using `T_Tree_<Species>_Cards_C` (alpha) and `_N`. Cards are single-sided quads, so they need two-sided rendering. Flip the normal on back faces if your engine doesn't do it for you.

### Wind weights

Every vertex has a wind weight in the `WindWeight` vertex colour:

| Vertex | Weight |
|---|---|
| Bark | 0 |
| Card, bottom edge (attached to the twig) | 0 |
| Card, top edge | 1 |

Use it in your foliage shader to sway the free edge of each card while its base stays attached. Only the values 0 and 1 are used, so sRGB or linear vertex colour import gives the same result.

## Billboard

`SM_Tree_<Species>_Billboard.fbx` holds a single 18-triangle mesh with one material slot, `Billboard`. It uses these textures:

| Texture | Content |
|---|---|
| `T_Tree_<Species>_Billboard_C.png` | 1024 × 1024 RGBA. Unlit colour of LOD0, with the alpha channel covering the tree. |
| `T_Tree_<Species>_Billboard_N.png` | 1024 × 1024. Normal map of LOD0 in camera space, DirectX convention (green down). The background is flat normal `(128, 128, 255)`. |

### Texture layout

The texture holds two orthographic views of LOD0 side by side, each 512 × 1024:

```
u=0          u=0.5          u=1
┌─────────────┬─────────────┐
│             │             │
│ front view  │  side view  │
│ (looking +Y)│ (looking -X)│
│             │             │
└─────────────┴─────────────┘
```

Each view is framed on the tree's bounding cylinder: centred on the trunk axis, as tall as the tree and as wide as the crown diameter. When the tree's shape doesn't match the 1 : 2 cell, treegen adjusts the pixel aspect.

### Mesh layout

The billboard is three vertical half-planes ("fins") that radiate from the trunk axis out to the crown radius, seen from above at 60°, 180° and 300°. Each fin runs from the base to the top of the tree in three rows (6 triangles), and maps part of one view:

| Fin direction | View | U at axis → U at rim |
|---|---|---|
| 180° | front | 0.25 → 0.0 |
| 300° | front | 0.25 → 0.5 |
| 60° | side | 0.75 → 1.0 |

Each fin's normal faces the camera it was baked from, so the billboard reads as a solid crown from any horizontal direction. Give it a two-sided, alpha-masked material that uses both textures.

## `<Species>.blend`

This is the editable source of the tree shape. It contains:

- a `Skeleton` collection with one poly curve per branch, named `Branch_00000`, `Branch_00012`, and so on. The name is the index of the branch's first node. Each curve's point radius is the branch radius at that point, and each curve stores custom properties `treegen_nodes`, `treegen_parent` and `treegen_level`;
- a `treegen_seed` custom property on the scene.

A fresh build overwrites it. `--from-blend` reads it and doesn't change it. See [Editing in Blender](Editing-in-Blender).

## `<Species>_LODs.blend`

A review file with all four LODs placed 15 m apart along X, and the `Bark` and `Cards` materials set up with the textures from `Textures/`. Cards use alpha clipping, and normal maps are converted from DirectX to OpenGL for display. The `Skeleton` and `Billboard` collections are present but hidden. Image paths are relative, so the file still works if you move the species folder.

It is rewritten on every build, so don't make edits in it that you want to keep.
