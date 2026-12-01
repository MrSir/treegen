# Quick Start

This walkthrough takes you from an empty folder to FBX files for a new species called `Oak`. It assumes you have finished [Installation](Installation) and set `BLENDER_PATH`.

## 1. Create the species folder

The folder name is the species name. The parameter file inside it has the same name in lower case.

```bash
mkdir -p ~/Trees/Oak
cp examples/example_broadleaf.json ~/Trees/Oak/oak.json
```

```
~/Trees/Oak/
  oak.json
```

## 2. Give it a name and shape

Open `oak.json`. The `name` field is only used in report headers, but keep it in step with the folder:

```json
{
	"name": "oak",
	"height": {"min": 16.0, "max": 22.0},
	"trunk": {"radius": 0.28, "flare": 1.6, "taper": 0.12, "wander": 6.0, "curve": 1.5},
	"branch_levels": [
		{"count": 12, "start": 0.3, "angle": 55.0, "length_ratio": 0.38, "radius_ratio": 0.45, "gravity_bend": 0.04, "twist": 137.5, "wander": 20.0, "curve": 18.0},
		{"count": 6, "start": 0.2, "angle": 45.0, "length_ratio": 0.35, "radius_ratio": 0.55, "gravity_bend": 0.08, "twist": 120.0, "wander": 30.0, "curve": 25.0},
		{"count": 4, "start": 0.15, "angle": 40.0, "length_ratio": 0.4, "radius_ratio": 0.6, "gravity_bend": 0.1, "twist": 90.0, "wander": 35.0, "curve": 30.0}
	],
	"crown": {"profile": [[0.0, 0.0], [0.28, 0.0], [0.35, 0.75], [0.6, 1.0], [0.85, 0.7], [1.0, 0.25]]},
	"leaf_cards": {"width": 0.55, "height": 0.6, "per_metre": 12.0, "tilt": 40.0, "atlas_grid": 4},
	"uv": {"bark_around": 2.0, "bark_along": 0.5, "card": 0.95}
}
```

In plain words, this file says:

- The tree is 16 to 22 m tall. The seed picks the exact height.
- The trunk is 0.28 m in radius at the base, flares to 1.6× that at the ground, and tapers to 12 % of the base radius at the top.
- There are three branch levels. 12 main limbs grow from the trunk, 6 branches grow from each limb, and 4 twigs grow from each branch.
- Nothing grows straight. `curve` bends the trunk gently (1.5° per metre) and the branches more, from 18° per metre on the limbs to 30° on the twigs. `wander` adds random meandering on top.
- The crown starts at 28 % of the height. It is widest at 60 % and narrows towards the top.
- Leaf cards are 0.55 × 0.6 m, about 12 per metre of twig, and use a 4 × 4 texture atlas.

Every field is described in [Species Parameters](Species-Parameters).

## 3. Check the budgets before building

`report` runs the whole generator without Blender and prints what each LOD will contain:

```bash
poetry run treegen report ~/Trees/Oak/oak.json
```

```
oak, height 16.81 m, 373 branches, crown side silhouette 73.5 m2
LOD    triangles   budget    bark   cards  card share  branches   card m2  x silh.  budget  status
LOD0        9880    12000    5190    4690      47.5%        373     782.4   10.65x       -  within budget
LOD1        5994     6000    2862    3132      52.3%        355     522.5    7.11x       -  within budget
LOD2        2996     3000    1642    1354      45.2%        245     224.6    3.06x       -  within budget
LOD3        1490     1500    1028     462      31.0%        161      74.9    1.02x       -  within budget
```

Try a few seeds to see how much the tree varies:

```bash
poetry run treegen report ~/Trees/Oak/oak.json --seed 7
```

The columns are explained in [LOD System](LOD-System#reading-the-report).

## 4. Build

```bash
poetry run treegen build --species-dir ~/Trees/Oak --seed 7
```

Blender runs in the background. When it finishes, the folder looks like this:

```
~/Trees/Oak/
  oak.json
  Oak.blend                      skeleton curves + seed, for --from-blend
  Oak_LODs.blend                 the four LODs side by side, for review
  Export/
    SM_Tree_Oak_LOD0.fbx
    SM_Tree_Oak_LOD1.fbx
    SM_Tree_Oak_LOD2.fbx
    SM_Tree_Oak_LOD3.fbx
    SM_Tree_Oak_Billboard.fbx
    T_Tree_Oak_Billboard_C.png   billboard colour + alpha
    T_Tree_Oak_Billboard_N.png   billboard normal map
```

Open `Oak_LODs.blend` in Blender to look at the result.

## 5. Add textures (optional)

Without textures, treegen uses flat brown for bark and flat green for cards, both in the LOD view and in the billboard bake. Add your textures to `Textures/` using the naming scheme in [Species Folder](Species-Folder#textures), then build again:

```
~/Trees/Oak/Textures/
  T_Tree_Oak_Bark_C.png
  T_Tree_Oak_Bark_N.png
  T_Tree_Oak_Bark_R.png
  T_Tree_Oak_Cards_C.png         RGBA, alpha cuts out the leaves
  T_Tree_Oak_Cards_N.png
```

## 6. Iterate

- Change parameters, run `report` until the numbers look right, then `build`.
- To keep the same tree shape but change only the cards or budgets, build with the same `--seed`.
- To move individual branches by hand, edit `Oak.blend` and rebuild with `--from-blend`. See [Editing in Blender](Editing-in-Blender).
- To check the tree against reference images, see [Reference Review](Reference-Review).
