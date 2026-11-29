# Species Folder

Each tree species lives in its own folder. The folder's name is the species name, and treegen derives every file name from it. Species folders belong to your game repository, not to treegen.

## Layout

```
<Species>/
  <species>.json          parameters (you write this)
  <Species>.blend         skeleton curves + seed (written by build, read by --from-blend)
  <Species>_LODs.blend    LOD view file (written by build)
  Textures/               source textures (you provide these, optional)
  Reference/              reference renders (you provide these, optional, used by round-sheet)
  Export/                 FBX files and billboard textures (written by build)
```

## Naming rules

Take a folder called `Oak` as an example:

| Path | Rule | Example |
|---|---|---|
| Parameter file | folder name in **lower case** + `.json` | `Oak/oak.json` |
| Species `.blend` | folder name + `.blend` | `Oak/Oak.blend` |
| LOD view file | folder name + `_LODs.blend` | `Oak/Oak_LODs.blend` |
| LOD meshes | `Export/SM_Tree_<folder>_LOD<n>.fbx` | `Oak/Export/SM_Tree_Oak_LOD0.fbx` |
| Billboard mesh | `Export/SM_Tree_<folder>_Billboard.fbx` | `Oak/Export/SM_Tree_Oak_Billboard.fbx` |
| Billboard textures | `Export/T_Tree_<folder>_Billboard_<C\|N>.png` | `Oak/Export/T_Tree_Oak_Billboard_C.png` |
| Source textures | `Textures/T_Tree_<folder>_<Bark\|Cards>_<C\|N\|R>.png` | `Oak/Textures/T_Tree_Oak_Bark_C.png` |
| Reference renders | `Reference/<view>.png` | `Oak/Reference/front.png` |

The folder name is used exactly as written, case included, everywhere except the parameter file. A folder called `RedMaple` needs `redmaple.json` and produces `SM_Tree_RedMaple_LOD0.fbx`.

The `name` field inside the JSON file has no effect on file names. It only appears in the header of `treegen report`.

The `SM_` (static mesh) and `T_` (texture) prefixes follow common Unreal Engine naming conventions.

## Textures

Textures are optional. Put them in `Textures/`:

| File | Content | Used by |
|---|---|---|
| `T_Tree_<Species>_Bark_C.png` | Bark base colour. | Billboard bake, LOD view |
| `T_Tree_<Species>_Bark_N.png` | Bark normal map. | LOD view |
| `T_Tree_<Species>_Bark_R.png` | Bark roughness, greyscale. | LOD view |
| `T_Tree_<Species>_Cards_C.png` | Leaf atlas base colour, **RGBA**. The alpha channel cuts out the leaves. | Billboard bake, LOD view |
| `T_Tree_<Species>_Cards_N.png` | Leaf atlas normal map. | LOD view |

How they are used:

- **Billboard bake:** Only the `_C` textures matter. The colour pass renders their colour unlit. For the cards, both the colour pass and the normal pass use the `_C` alpha as a cut-out. If a `_C` texture is missing, that slot renders in a flat preview colour (brown bark, green cards) and is fully opaque.
- **LOD view file:** The `Bark` and `Cards` materials get a Principled BSDF that uses whatever textures exist. Cards use alpha clipping. Missing textures are skipped.
- **FBX files:** Textures are never embedded or referenced (`path_mode="STRIP"`). The FBX files carry material slot names only, and you assign textures in your engine. See [Output Assets](Output-Assets).

### Normal map convention

Normal maps are expected in **DirectX convention (green pointing down)**, which is what Unreal Engine uses. When the LOD view file shows a normal map in Blender, which uses the OpenGL convention, treegen flips the green channel. The baked billboard normal map is written in the same DirectX convention.

### Card atlas layout

Leaf cards sample a square atlas divided into a grid of `atlas_grid × atlas_grid` cells: 2 × 2 or 4 × 4. Each card picks one cell at random. The UV origin is at the **bottom left**. Column 0 is on the left and row 0 at the bottom.

```
atlas_grid: 4

 v=1 ┌────┬────┬────┬────┐
     │0,3 │1,3 │2,3 │3,3 │
     ├────┼────┼────┼────┤
     │0,2 │1,2 │2,2 │3,2 │
     ├────┼────┼────┼────┤
     │0,1 │1,1 │2,1 │3,1 │
     ├────┼────┼────┼────┤
     │0,0 │1,0 │2,0 │3,0 │
 v=0 └────┴────┴────┴────┘
    u=0                 u=1
     (column,row)
```

Draw each leaf cluster with its **stem at the bottom centre of its cell**. The card is anchored to the twig at its bottom edge and extends away from the twig along the card's height. The `uv.card` and `uv.card_width` parameters shrink the area of the cell the card samples, centred in the cell, which leaves a margin against bleeding from neighbouring cells. See [Species Parameters](Species-Parameters#uv).

### Bark layout

Bark UVs wrap around each tube (U) and run along it (V):

- U goes from `0` to `uv.bark_around` around the circumference. With `bark_around: 2.0`, the texture repeats twice around every tube.
- V is `uv.bark_along` × the distance from the tree base along the branch path, in metres. V continues from parent to child, so the texture doesn't jump where a branch leaves its parent.

With `uv.branch_bark`, branches (every level except the trunk) map into a vertical strip of the bark texture instead, for example a finer or smoother bark in the right-hand quarter. See [Species Parameters](Species-Parameters#branch_bark).

## Reference renders

Put reference images of the real tree, or of a target look, in `Reference/`. Name them after the view they show, for example `front.png` and `side.png`. `treegen round-sheet` pairs them with your renders by file name. See [Reference Review](Reference-Review).

## `Textures/cards_atlas.json`

treegen reserves this path for an atlas description file. The core library can write such a file (see [Architecture](Architecture#texture-tooling-library-only)), but `treegen build` neither reads nor writes it at the moment.

## Keeping species folders in version control

A sensible split for a game repository:

| Commit | Usually ignore or use LFS |
|---|---|
| `<species>.json` | `<Species>_LODs.blend` (rebuilt every time) |
| `<Species>.blend` if you edit skeletons by hand | `Export/` if your engine import is the source of truth |
| `Textures/`, `Reference/` (LFS) | |
