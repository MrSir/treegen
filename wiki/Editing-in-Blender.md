# Editing in Blender

Procedural generation gets you most of the way. When one limb is in an awkward place, or the trunk should lean towards a path, you can fix it by hand. Change the skeleton in `<Species>.blend`, then rebuild with `--from-blend`. The LODs, cards and billboard are all regenerated from your edited skeleton.

## Workflow

```bash
# 1. Generate a tree you mostly like
poetry run treegen build --species-dir ~/Trees/Oak --seed 7

# 2. Edit ~/Trees/Oak/Oak.blend in Blender and save it

# 3. Rebuild from the edited skeleton
poetry run treegen build --species-dir ~/Trees/Oak --from-blend
```

`--seed` is ignored with `--from-blend`. The seed saved in the `.blend` (`treegen_seed` on the scene) is used for card placement, so the cards land as before wherever the twigs haven't moved.

> **Warning:** Running `build` **without** `--from-blend` overwrites `Oak.blend` and throws away your edits. Commit or back up the `.blend` once you have edited it.

## What's in the file

Open `Oak.blend`. The `Skeleton` collection holds one **poly curve per branch**:

```
Scene Collection
└─ Skeleton
   ├─ Branch_00000     trunk
   ├─ Branch_00068     a level-1 limb
   ├─ Branch_00079     a level-2 branch on it
   └─ …
```

- The number in the name is the index of the branch's first node.
- Each curve point is a skeleton node. The point's **radius** is the branch radius there. The curves have a bevel of depth 1, so the radius is visible as tube thickness in the viewport.
- Custom properties (Object Properties ▸ Custom Properties) link the curves together:

| Property | Meaning |
|---|---|
| `treegen_nodes` | Skeleton node index of each point, in order. |
| `treegen_parent` | Node index the branch's first point hangs from (`-1` for a root trunk). |
| `treegen_level` | Branch level (`0` = trunk). |

## What you can change

| Edit | Supported | How |
|---|---|---|
| Move points | ✅ | Edit Mode, select points, `G`. |
| Move, rotate or scale a whole branch | ✅ | Object Mode transforms. They are applied when the file is read (`matrix_world`). |
| Change thickness | ✅ | Edit Mode, select points, `Alt+S` (Shrink/Fatten radius). |
| Add or delete points | ❌ | The point count must match `treegen_nodes`. |
| Delete a branch | ❌ | Node indices must stay contiguous. To hide a branch, shrink it instead (see below). |
| Add a branch | ❌ | |
| Change `treegen_*` properties | ❌ | Leave them as they are. |

Moving a parent branch doesn't move its children. Each curve is read independently in world space. If you move a limb, also select its child curves (and theirs) and move them together. Otherwise they will float where the limb used to be.

### Hiding a branch you don't want

Branches can't be deleted. You can make one negligible instead:

- scale its radius down with `Alt+S`, and
- pull its points back to its first point, so that it becomes very short.

A very short branch costs only a handful of triangles (at least one tube span). Its twigs get few cards, or none.

## What is recomputed

The rebuild reads back each node's position, radius, parent and level. It recomputes the distance along the branch path, so bark UVs stay continuous after edits. It then runs the normal pipeline (cards, LOD reduction, meshing, billboard, export) on the edited skeleton, using the current parameter file.

Parameters that act only after the skeleton stage still apply: `leaf_cards`, `uv`, `lod_budgets`, `card_area_budgets`, `spread_lod_drops`, and `bare` (which twigs get cards). Parameters that shape the skeleton (`height`, `trunk`, the shape fields of `branch_levels`, `crown`) have no effect, because the skeleton comes from the file.

Cards go on the highest branch level found in the skeleton. `bare` is looked up by level number, so keep `branch_levels` as long as it was when you generated the tree.

## Errors you might see

| Message | Cause |
|---|---|
| `species .blend not found for --from-blend: …/Oak.blend` | No fresh build has been run yet. |
| `collection Skeleton not found in the .blend` | The collection was renamed or deleted. |
| `scene Scene has no treegen_seed property` | The scene's custom property was removed. |
| `Branch_00068: has 9 points, expected 8; adding or removing points is not supported` | Points were added or deleted. |
| `Branch_00068: needs to be a curve with exactly one spline` | The curve was converted or joined. |
| `Skeleton: node indices are not 0..1234` | A branch curve was deleted, or its `treegen_nodes` were edited. |
| `nodes[12].parent: 99 must be an earlier node` | The `treegen_parent` values were edited. |

All of them exit with code 1, and `Oak.blend` is left as it was.
