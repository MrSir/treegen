# Species Recipes

These are working species files you can copy and adapt. Each one passes validation and fits its budgets. The report output shown is for the default seed `1`.

To try one, save it as `<folder>/<folder in lower case>.json` and run `treegen report` on it. See [Species Parameters](Species-Parameters) for every field.

- [Broadleaf (the bundled example)](#broadleaf)
- [Forked oak](#forked-oak)
- [Multi-stem birch](#multi-stem-birch)
- [Young spruce](#young-spruce)
- [Weeping willow](#weeping-willow)
- [Tuning tips](#tuning-tips)

---

## Broadleaf

`examples/example_broadleaf.json` in the repository. A single trunk, three branch levels and a round crown. Besides the required fields it sets only `wander` and `curve`, on the trunk and on every branch level, so no branch grows straight. It leaves out `lod_budgets`, so the default LOD budgets apply.

```json
{
	"name": "example_broadleaf",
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

```
example_broadleaf, height 16.81 m, 373 branches, crown side silhouette 73.5 m2
LOD    triangles   budget    bark   cards  card share  branches   card m2  x silh.  budget  status
LOD0        9880    12000    5190    4690      47.5%        373     782.4   10.65x       -  within budget
LOD1        5994     6000    2862    3132      52.3%        355     522.5    7.11x       -  within budget
LOD2        2996     3000    1642    1354      45.2%        245     224.6    3.06x       -  within budget
LOD3        1490     1500    1028     462      31.0%        161      74.9    1.02x       -  within budget
```

---

## Forked oak

The trunk splits into two leaders a little below mid-height. The trunk and the main limbs wander. Cards grow on far LODs to keep the crown full, and drops are spread over the height so that the lean LODs don't go bald at the bottom.

What makes it work:

- `trunk.fork` creates the Y split. `wander` on the trunk and on level 1 breaks up straight lines.
- `leaf_cards.lod_scales` enlarges cards on LOD1–3.
- `spread_lod_drops: true` makes lower LODs remove branches evenly over the height.

```json
{
	"name": "forked_oak",
	"height": {"min": 14.0, "max": 18.0},
	"trunk": {"radius": 0.35, "flare": 1.8, "taper": 0.15, "wander": 25.0, "fork": {"at": 0.45, "angle": 35.0, "radius_ratio": 0.75}},
	"branch_levels": [
		{"count": 10, "start": 0.35, "angle": 60.0, "length_ratio": 0.4, "radius_ratio": 0.45, "gravity_bend": 0.03, "twist": 137.5, "wander": 30.0},
		{"count": 5, "start": 0.2, "angle": 45.0, "length_ratio": 0.4, "radius_ratio": 0.55, "gravity_bend": 0.06, "twist": 120.0},
		{"count": 4, "start": 0.15, "angle": 40.0, "length_ratio": 0.45, "radius_ratio": 0.6, "gravity_bend": 0.1, "twist": 90.0}
	],
	"crown": {"profile": [[0.0, 0.0], [0.3, 0.0], [0.4, 0.9], [0.65, 1.0], [0.9, 0.6], [1.0, 0.2]]},
	"leaf_cards": {"width": 0.6, "height": 0.6, "per_metre": 10.0, "tilt": 35.0, "atlas_grid": 4, "lod_scales": [1.0, 1.15, 1.4, 1.8]},
	"uv": {"bark_around": 2.0, "bark_along": 0.5, "card": 0.95},
	"spread_lod_drops": true
}
```

```
forked_oak, height 14.54 m, 470 branches, crown side silhouette 74.6 m2
LOD    triangles   budget    bark   cards  card share  branches   card m2  x silh.  budget  status
LOD0       11668    12000    6406    5262      45.1%        444     956.5   12.83x       -  within budget
LOD1        5992     6000    2996    2996      50.0%        367     723.9    9.71x       -  within budget
LOD2        3000     3000    1632    1368      45.6%        245     483.2    6.48x       -  within budget
LOD3        1492     1500     948     544      36.5%        152     317.4    4.26x       -  within budget
```

---

## Multi-stem birch

Three slender stems curve gently away from a shared base. Branches face outwards, leaves hang, and branches use a separate strip of the bark texture. Card coverage is checked against per-LOD area budgets.

What makes it work:

- `trunk.stems` grows three trunks. `outward_arc: 200` keeps the branches off the inside of the clump, and `upturn` brings the stems back towards vertical.
- `trunk.curve` gives each stem a slight bow.
- `leaf_cards.hang` makes the cards droop. `uv.card_width` samples a narrower part of each atlas cell, which suits slim birch leaf clusters.
- `uv.branch_bark` maps the branches into the right-hand quarter of the bark texture.
- `card_area_budgets` sets per-LOD targets for card area. See [LOD System](LOD-System#card-area-budgets).

```json
{
	"name": "clump_birch",
	"height": {"min": 10.0, "max": 13.0},
	"trunk": {"radius": 0.12, "flare": 1.3, "taper": 0.2, "curve": 4.0, "stems": {"count": 3, "spacing": 0.25, "splay": 12.0, "upturn": 0.05, "outward_arc": 200.0}},
	"branch_levels": [
		{"count": 14, "start": 0.4, "angle": 50.0, "length_ratio": 0.3, "radius_ratio": 0.4, "gravity_bend": 0.1, "twist": 137.5},
		{"count": 5, "start": 0.2, "angle": 40.0, "length_ratio": 0.45, "radius_ratio": 0.5, "gravity_bend": 0.25, "twist": 120.0}
	],
	"crown": {"profile": [[0.0, 0.0], [0.35, 0.0], [0.45, 0.8], [0.7, 1.0], [1.0, 0.3]]},
	"leaf_cards": {"width": 0.4, "height": 0.5, "per_metre": 9.0, "tilt": 50.0, "atlas_grid": 2, "hang": true},
	"uv": {"bark_around": 1.0, "bark_along": 0.4, "card": 0.9, "card_width": 0.8, "branch_bark": {"u": [0.75, 1.0], "along": 0.8}},
	"lod_budgets": [9000, 4500, 2200, 1000],
	"card_area_budgets": [14.0, 9.0, 4.0, 2.0]
}
```

```
clump_birch, height 10.40 m, 255 branches, crown side silhouette 28.6 m2
LOD    triangles   budget    bark   cards  card share  branches   card m2  x silh.  budget  status
LOD0        7920     9000    4434    3486      44.0%        255     351.5   12.30x   14.0x  within budget
LOD1        4488     4500    2076    2412      53.7%        254     242.6    8.49x    9.0x  within budget
LOD2        2194     2200    1194    1000      45.6%        175      99.0    3.46x    4.0x  within budget
LOD3         988     1000     672     316      32.0%        107      30.7    1.08x    2.0x  within budget
```

---

## Young spruce

A conical conifer. A single tapering trunk carries many near-horizontal whorls of branches that start close to the ground. The lowest branches are short and bare. Only two levels are used, so the cards sit on level-2 shoots.

What makes it work:

- A large first-level `count` (40) with `start: 0.08` and `angle: 85` builds dense horizontal tiers. A low `angle_jitter` keeps them regular.
- The crown profile is widest at the bottom and narrows to a point.
- `bare` on level 1 shortens the branches in the lowest 15 % of the height.
- `keep_on_dropped_branches` keeps the foliage when lean LODs remove branches, so the cone stays full.
- The budgets are tighter than the defaults, because conifers in a forest are usually small on screen.

```json
{
	"name": "young_spruce",
	"height": {"min": 9.0, "max": 12.0},
	"trunk": {"radius": 0.2, "flare": 1.4, "taper": 0.05},
	"branch_levels": [
		{"count": 40, "start": 0.08, "angle": 85.0, "length_ratio": 0.35, "radius_ratio": 0.3, "gravity_bend": 0.12, "twist": 137.5, "angle_jitter": 0.08, "bare": {"below": 0.15, "length": 0.4}},
		{"count": 4, "start": 0.2, "angle": 50.0, "length_ratio": 0.35, "radius_ratio": 0.5, "gravity_bend": 0.05, "twist": 180.0}
	],
	"crown": {"profile": [[0.0, 1.0], [0.1, 1.0], [0.5, 0.65], [0.9, 0.2], [1.0, 0.05]]},
	"leaf_cards": {"width": 0.5, "height": 0.7, "per_metre": 6.0, "tilt": 20.0, "atlas_grid": 2, "keep_on_dropped_branches": true},
	"uv": {"bark_around": 1.0, "bark_along": 0.5, "card": 0.95},
	"lod_budgets": [4500, 2800, 2000, 1200]
}
```

```
young_spruce, height 9.40 m, 201 branches, crown side silhouette 32.4 m2
LOD    triangles   budget    bark   cards  card share  branches   card m2  x silh.  budget  status
LOD0        3946     4500    2734    1212      30.7%        201     215.8    6.65x       -  within budget
LOD1        2364     2800    1524     840      35.5%        201     148.9    4.59x       -  within budget
LOD2        1872     2000    1300     572      30.6%        201     101.5    3.13x       -  within budget
LOD3        1196     1200     802     394      32.9%        132      69.6    2.15x       -  within budget
```

---

## Weeping willow

Long, heavily drooping shoots hang from a few arching main limbs. Narrow, tall cards hang down along them.

What makes it work:

- A level-2 `gravity_bend` of `0.9` with a long `length_ratio` (`0.7`) pulls the shoots into curtains. A higher `length_jitter` varies their length.
- `hang: true` with a low `tilt` keeps the cards hanging along the shoots.
- Narrow cards (`width: 0.25`, `height: 0.7`) sample a slim part of each cell (`card_width: 0.6`).
- `lod_scales` and `spread_lod_drops` keep the curtains evenly filled on far LODs.

```json
{
	"name": "weeping_willow",
	"height": {"min": 9.0, "max": 12.0},
	"trunk": {"radius": 0.3, "flare": 1.5, "taper": 0.2, "wander": 20.0},
	"branch_levels": [
		{"count": 9, "start": 0.35, "angle": 50.0, "length_ratio": 0.45, "radius_ratio": 0.45, "gravity_bend": 0.05, "twist": 137.5, "wander": 15.0},
		{"count": 16, "start": 0.2, "angle": 60.0, "length_ratio": 0.7, "radius_ratio": 0.4, "gravity_bend": 0.9, "twist": 137.5, "length_jitter": 0.3}
	],
	"crown": {"profile": [[0.0, 0.0], [0.3, 0.0], [0.4, 0.8], [0.7, 1.0], [1.0, 0.6]]},
	"leaf_cards": {"width": 0.25, "height": 0.7, "per_metre": 7.0, "tilt": 10.0, "atlas_grid": 2, "hang": true, "lod_scales": [1.0, 1.2, 1.5, 2.0]},
	"uv": {"bark_around": 2.0, "bark_along": 0.5, "card": 0.95, "card_width": 0.6},
	"lod_budgets": [10000, 5000, 2500, 1200],
	"spread_lod_drops": true
}
```

```
weeping_willow, height 9.40 m, 154 branches, crown side silhouette 35.2 m2
LOD    triangles   budget    bark   cards  card share  branches   card m2  x silh.  budget  status
LOD0        7634    10000    3608    4026      52.7%        154     355.5   10.10x       -  within budget
LOD1        4806     5000    1990    2816      58.6%        154     358.0   10.17x       -  within budget
LOD2        2274     2500     834    1440      63.3%        113     287.2    8.16x       -  within budget
LOD3        1156     1200     454     702      60.7%         74     249.5    7.09x       -  within budget
```

---

## Tuning tips

| Symptom | Try |
|---|---|
| The crown looks like a lollipop | Lower the first crown width points, or raise level-1 `start`, so the crown begins higher. Add `wander`. |
| Branches look too regular | Increase `twist_jitter`, `angle_jitter`, `length_jitter`. Add a little `wander`. |
| The tree looks like a bottle brush | Lower `count` on the twig level and raise `length_ratio`, so there are fewer, longer twigs. |
| Branches point at the sky | Raise `gravity_bend`, or raise `angle`. |
| Far LODs look see-through | Use `lod_scales` above 1 for LOD2 and LOD3, or `keep_on_dropped_branches: true`. |
| Far LODs lose all their lower branches | Set `spread_lod_drops: true`. |
| LOD3 has no cards at all | The bark alone uses up the budget. Raise `lod_budgets[3]`, or thin the skeleton (fewer, longer branches). See [LOD System](LOD-System#cards-vanish-on-low-lods). |
| `report` fails with `needs N triangles with every branch dropped` | The trunk alone is over the budget. Raise that LOD's budget. See [Troubleshooting](Troubleshooting). |
| Bark on thin twigs looks stretched lengthwise | Every tube wraps the same U range whatever its radius. Use `uv.branch_bark` with a higher `along` for branches. |

Make one change at a time, run `report`, and check a few seeds (`--seed 1`, `--seed 7`, `--seed 42`) before you run `build`.
