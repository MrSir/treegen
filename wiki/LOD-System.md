# LOD System

Every build produces four LODs, `LOD0` (closest) to `LOD3` (farthest), plus a billboard. Each LOD fits a triangle budget. treegen gets there by lowering the tube resolution, keeping fewer cards and dropping whole branches.

## Budgets

```json
"lod_budgets": [12000, 6000, 3000, 1500]
```

These are the defaults. Each value is the most triangles that LOD may have, bark and cards together. A budget is a ceiling, not a target. treegen keeps as much of the tree as fits.

## What changes per LOD

Three things are fixed per LOD in `constants.py`:

| LOD | Ring segments (trunk) | Tube rings per metre | Card density |
|---|---|---|---|
| 0 | 10 | 1.5 | 1.00 |
| 1 | 7 | 0.75 | 0.70 |
| 2 | 5 | 0.4 | 0.50 |
| 3 | 4 | 0.2 | 0.35 |

- **Ring segments** are the number of sides of the trunk tube. Thinner branches get fewer: `ceil(segments × sqrt(radius / trunk base radius))`, clamped between 3 and the LOD's maximum.
- **Tube rings per metre** sets how finely tubes follow their curve. Every branch has at least one span.
- **Card density** is the fraction of cards that may appear at all. Only cards with rank below it are candidates. Because ranks are random and fixed per card, the LOD1 cards are a subset of the LOD0 cards, LOD2's are a subset of LOD1's, and so on.

A tube's triangle count is `2 × ring segments × spans`, and a card is 2 triangles.

## Fitting a LOD into its budget

For each LOD, the reducer does the following:

1. **Starts from the branches the previous LOD kept.** LOD0 starts with all of them, and dropped branches never return on later LODs.
2. **Sorts the branches into a drop order.** The trunk and leaders are never dropped. See [Drop order](#drop-order).
3. **Checks the floor.** If even trunk-only (every droppable branch removed) is over the budget, the build fails with:
   ```
   error: LOD3 needs 32 triangles with every branch dropped (4 ring segments, 0.2 segments per metre); its budget is 10
   ```
4. **Binary searches** for the smallest number of drops, taken from the front of the order, that fits the budget. Dropping a branch also drops every branch that grows from it.
5. **Picks the cards.** These are the candidate cards on the kept branches, lowest rank first, limited by the [card share](#card-share).

The triangle count includes the cards. Dropping a branch therefore saves its bark *and* removes the cards on its twigs.

## Card share

Cards may use at most **70 %** of a LOD's triangles (`MAX_CARD_TRIANGLE_SHARE`). With `B` bark triangles, a LOD can have at most about `0.7 × B / (2 × 0.3)` cards. This stops very lean LODs from turning into a cloud of floating cards with almost no bark under them.

The `card share` column of the report shows the actual share. If it goes above 70 %, the LOD is flagged `OVER BUDGET`. That can happen when `lod_scales` or the triangle budget leaves the reducer no other choice.

## Drop order

`spread_lod_drops` chooses which branches go first.

### `false` (default): thinnest first

Branches are sorted by base radius, then by length. Small twigs disappear first and large limbs last. This keeps the main structure intact. On some species, though, the lower crown empties first, because that is often where the thinnest branches are.

### `true`: spread over the height

All non-trunk branches are sorted by the height where they start. They are then dropped in **bit-reversed** order of that list. The first drops come from the middle, the next from the quarter points, then the eighths, and so on. Each LOD thins the tree evenly from bottom to top instead of eating into one region.

```
height order:  0 1 2 3 4 5 6 7
drop order:    0 4 2 6 1 5 3 7    (index bits reversed: 000 100 010 110 001 …)
```

Use it when lower LODs look patchy or bald in one area.

## Keeping foliage on lean LODs

### `keep_on_dropped_branches`

```json
"leaf_cards": {"…": "…", "keep_on_dropped_branches": true}
```

Normally, cards belong to their twig and disappear when it is dropped. With this flag, all cards are treated as belonging to the trunk, so they survive any branch drop. The card density and the 70 % share still apply. On lean LODs you get floating foliage that keeps the crown's volume, which is what you usually want at a distance.

### `lod_scales`

```json
"leaf_cards": {"…": "…", "lod_scales": [1.0, 1.15, 1.4, 1.8]}
```

This scales every card on each LOD around its anchor. Bigger cards on far LODs make up for having fewer of them. The triangle count doesn't change.

## Cards vanish on low LODs

If a LOD shows `0` cards, its budget is so tight that the reducer had to drop every twig. Unless `keep_on_dropped_branches` is on, no twig means no card. The fixes:

- raise that LOD's budget;
- use `keep_on_dropped_branches: true`;
- simplify the skeleton: fewer levels, a lower `count`, longer branches.

## Card area budgets

```json
"card_area_budgets": [14.0, 9.0, 4.0, 2.0]
```

Triangle counts don't tell you about **overdraw**: how many layers of alpha-tested cards the GPU shades. `card_area_budgets` sets a per-LOD ceiling on:

```
total card area (m²)  /  crown side silhouette area (m²)
```

- *Total card area* is the summed area of all card quads on that LOD.
- *Crown side silhouette* is the area the LOD0 cards cover when projected along X and along Y, averaged. It is measured on a 10 cm grid.

A ratio of 10× means that, on average, a ray through the crown from the side crosses about ten card layers (counting both views together).

You can give 1 to 4 values. LODs without a value aren't checked. The budget **only affects the report status**. It doesn't change the geometry. To lower the ratio, lower `per_metre`, the card size or `lod_scales`, or tighten the triangle budgets.

## Reading the report

```
clump_birch, height 10.40 m, 255 branches, crown side silhouette 28.6 m2
LOD    triangles   budget    bark   cards  card share  branches   card m2  x silh.  budget  status
LOD0        7920     9000    4434    3486      44.0%        255     351.5   12.30x   12.0x  OVER BUDGET
LOD1        4488     4500    2076    2412      53.7%        254     242.6    8.49x    8.0x  OVER BUDGET
LOD2        2194     2200    1194    1000      45.6%        175      99.0    3.46x    4.0x  within budget
LOD3         988     1000     672     316      32.0%        107      30.7    1.08x    2.0x  within budget
```

The header line shows the species name, the generated height, the total number of branches (the trunk and leaders included) and the crown side silhouette.

| Column | Meaning |
|---|---|
| `triangles` | Total triangles on this LOD (bark + cards). |
| `budget` (first) | Triangle budget from `lod_budgets`. |
| `bark` | Tube triangles. |
| `cards` | Card triangles (2 per card). |
| `card share` | `cards / triangles`. Must be ≤ 70 %. |
| `branches` | Branches kept on this LOD, including trunk and leaders. |
| `card m2` | Total card area. |
| `x silh.` | `card m2 / crown side silhouette`. |
| `budget` (second) | Card area budget from `card_area_budgets`, or `-` if not set. |
| `status` | `within budget` if the triangles, the card share and the card area ratio are all within their limits. Otherwise `OVER BUDGET`. |

In this example, LOD0 and LOD1 have more card layers than their area budgets allow. Raising those budgets to 14 and 9 (as in the [birch recipe](Species-Recipes#multi-stem-birch)), or lowering `per_metre`, makes every row `within budget`.

## Tuning workflow

1. Set `lod_budgets` to your engine's targets for this tree's typical screen size.
2. Run `treegen report` on a few seeds.
3. If LOD0 is far under budget, add detail: more twigs, cards or levels. If LOD3 fails the floor check, raise its budget or simplify the trunk.
4. Look at `branches` and `cards` on LOD2 and LOD3. If they collapse, use `keep_on_dropped_branches`, `lod_scales` and `spread_lod_drops`.
5. Build, open `<Species>_LODs.blend`, and compare the four LODs side by side.
