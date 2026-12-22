# Species Parameters

A species is described by a single JSON file. treegen checks every value when it reads the file and stops with a precise error such as `trunk.taper: 2.0 is outside [0.01, 1.0]` if anything is wrong. Unknown keys are ignored.

Conventions on this page:

- **Fractions** are relative values, usually of the tree height or of the parent branch length.
- **Angles** are in degrees.
- **Lengths** are in metres. The FBX files are exported in metres too.
- **Per metre** values (wander, curve, gravity bend) apply over each metre of branch length, so longer branches deflect more.
- *Required* fields must be present. *Optional* fields show their default.

## Complete example

Every optional field is filled in below. Note that `trunk.fork` and `trunk.stems` can't be used together, so this file uses `fork`.

```json
{
	"name": "full_example",
	"height": {"min": 14.0, "max": 18.0},
	"trunk": {
		"radius": 0.35, "flare": 1.8, "taper": 0.15,
		"wander": 25.0, "curve": 2.0,
		"fork": {"at": 0.45, "angle": 35.0, "radius_ratio": 0.75}
	},
	"branch_levels": [
		{
			"count": 10, "start": 0.35, "angle": 60.0,
			"length_ratio": 0.4, "radius_ratio": 0.45,
			"gravity_bend": 0.03, "twist": 137.5,
			"wander": 30.0, "curve": 0.0,
			"twist_jitter": 20.0, "angle_jitter": 0.15, "length_jitter": 0.15,
			"bare": {"below": 0.4, "length": 0.3}
		},
		{"count": 5, "start": 0.2, "angle": 45.0, "length_ratio": 0.4, "radius_ratio": 0.55, "gravity_bend": 0.06, "twist": 120.0},
		{"count": 4, "start": 0.15, "angle": 40.0, "length_ratio": 0.45, "radius_ratio": 0.6, "gravity_bend": 0.1, "twist": 90.0}
	],
	"crown": {"profile": [[0.0, 0.0], [0.3, 0.0], [0.4, 0.9], [0.65, 1.0], [0.9, 0.6], [1.0, 0.2]]},
	"leaf_cards": {
		"width": 0.6, "height": 0.6, "per_metre": 10.0, "tilt": 35.0, "atlas_grid": 4,
		"keep_on_dropped_branches": false,
		"lod_scales": [1.0, 1.15, 1.4, 1.8],
		"hang": false
	},
	"uv": {
		"bark_around": 2.0, "bark_along": 0.5,
		"card": 0.95, "card_width": 0.9,
		"branch_bark": {"u": [0.75, 1.0], "along": 1.0}
	},
	"lod_budgets": [12000, 6000, 3000, 1500],
	"card_area_budgets": [14.0, 10.0, 7.0, 5.0],
	"spread_lod_drops": true
}
```

## Top level

| Key | Type | Required | Default | Description |
|---|---|---|---|---|
| `name` | string | yes | | Display name, used in the `report` header only. |
| `height` | object | yes | | [Tree height range](#height). |
| `trunk` | object | yes | | [Trunk shape](#trunk). |
| `branch_levels` | list of 1–4 objects | yes | | [Branch levels](#branch_levels), from the trunk outwards. |
| `crown` | object | yes | | [Crown envelope](#crown). |
| `leaf_cards` | object | yes | | [Leaf cards](#leaf_cards). |
| `uv` | object | yes | | [Texture coordinates](#uv). |
| `lod_budgets` | list of 4 integers | no | `[12000, 6000, 3000, 1500]` | Maximum triangles for LOD0–LOD3. Each value within `2..1000000`. See [LOD System](LOD-System). |
| `card_area_budgets` | list of 1–4 numbers | no | none | Maximum card-area-to-silhouette ratio per LOD, each within `0.1..100`. The report flags LODs above it. It does **not** change the geometry. See [LOD System](LOD-System#card-area-budgets). |
| `spread_lod_drops` | bool | no | `false` | How LODs choose which branches to drop. `false` drops the thinnest branches first. `true` spreads the drops evenly over the height. See [LOD System](LOD-System#drop-order). |

---

## `height`

| Key | Type | Range | Description |
|---|---|---|---|
| `min` | number | `0.5..100` | Minimum tree height in metres. |
| `max` | number | `0.5..100`, `>= min` | Maximum tree height in metres. |

The seed picks a height uniformly between `min` and `max`. After the skeleton is grown, it is scaled so that its highest point is exactly that height. Use `min == max` for a fixed height.

---

## `trunk`

| Key | Type | Required | Range | Default | Description |
|---|---|---|---|---|---|
| `radius` | number | yes | `0.005..5` | | Trunk radius at the base, in metres, before flare. |
| `flare` | number | yes | `1..4` | | Radius multiplier at the ground. It eases back to 1 over the bottom 8 % of the trunk. `1` means no flare. |
| `taper` | number | yes | `0.01..1` | | Radius at the top as a fraction of the base radius. The taper is linear. `1` gives a cylinder. |
| `wander` | number | no | `0..180` | `0` | Random sideways meandering, in degrees per metre. Small values (10–30) give natural irregularity. |
| `curve` | number | no | `0..90` | `0` | Steady bend in one random direction, in degrees per metre. |
| `fork` | object | no | | none | Splits the trunk into two leaders. See [`fork`](#fork). |
| `stems` | object | no | | none | Grows several trunks from the ground. See [`stems`](#stems). |
| `gnarl` | object | no | | none | Small kinks. See [`gnarl`](#gnarl). |
| `segments_per_metre` | list of 1–4 numbers | no | `0.1..20` each | none | Mesh rings per metre of the trunk at LOD0, LOD1 and so on, in place of the standard density. Missing LODs keep the standard. More rings show finer trunk `gnarl` and cost triangles from the LOD budget. |

`fork` and `stems` can't both be set.

The trunk also leans by a random 0–3° in a random direction.

### `gnarl`

Small side-to-side kinks that do not add up, so a branch keeps its course. Allowed on `trunk` and on every `branch_levels` entry.

| Key | Type | Range | Description |
|---|---|---|---|
| `amplitude` | number | `0..1` | Distance of each kink from the smooth path, in metres. |
| `spacing` | number | `0.25..10` | Distance between kinks along the branch, in metres. Kinks closer than the LOD ring spacing (about 0.67 m at LOD0) are lost. |

```json
"gnarl": {"amplitude": 0.1, "spacing": 1.4}
```

### `fork`

The trunk bends at a height and a second leader grows away on the other side, like a Y.

| Key | Type | Range | Description |
|---|---|---|---|
| `at` | number | `0.05..0.95` | Fork height as a fraction of the trunk length. |
| `angle` | number | `0..90` | Total angle between the two leaders. Each leader bends by half of it. |
| `radius_ratio` | number | `0.1..1` | Radius of both leaders above the fork, as a fraction of the trunk radius at that height. |

```json
"trunk": {"radius": 0.35, "flare": 1.8, "taper": 0.15, "fork": {"at": 0.45, "angle": 35.0, "radius_ratio": 0.75}}
```

Branches of the first level are spread over the trunk and both leaders.

### `stems`

Several trunks grow from around the base, as in a multi-stemmed birch or a coppiced tree.

| Key | Type | Range | Description |
|---|---|---|---|
| `count` | integer | `2..6` | Number of stems. |
| `spacing` | number | `0..2` | Distance of each stem's base from the centre, in metres. |
| `splay` | number | `0..60` | Outward lean of each stem, in degrees (±25 % random). |
| `upturn` | number | `0..5` | How strongly the stems curve back up towards vertical as they grow. This is a negative gravity bend, per metre. |
| `outward_arc` | number | `0..360` | Limits the first-level branches of each stem to an arc of this many degrees facing away from the centre. Small values keep the inside of the clump clear. `360` lets branches grow all round. |

Stems are spaced evenly around the centre (±15° random), each 0–12 % shorter than the tree height.

```json
"trunk": {"radius": 0.12, "flare": 1.3, "taper": 0.2, "stems": {"count": 3, "spacing": 0.25, "splay": 12.0, "upturn": 0.05, "outward_arc": 200.0}}
```

---

## `branch_levels`

A list of 1 to 4 levels. Level 1 grows from the trunk, level 2 from level 1, and so on. **Leaf cards grow only on the last level**, the twigs.

| Key | Type | Required | Range | Default | Description |
|---|---|---|---|---|---|
| `count` | integer | yes | `1..200` | | Children per parent branch. |
| `start` | number | yes | `0..0.95` | | Where children start along the parent, as a fraction of its length. Children are spread from here to 97 % of the parent's length. |
| `angle` | number | yes | `0..180` | | Angle between child and parent, in degrees. `90` is perpendicular. Values above 90 point backwards or downwards. |
| `length_ratio` | number | yes | `0.01..2` | | Child length as a fraction of the parent's length. On level 1 this is also multiplied by the [crown](#crown) width at that height. |
| `end_angle` | number | no | `0..180` | same as `angle` | Angle of the children near the parent's tip. The angle changes linearly from `angle` at `start` to `end_angle`, so a smaller value turns branches upwards towards the top of a trunk. |
| `radius_ratio` | number | yes | `0.01..1` | | Child base radius as a fraction of the parent's radius where the child attaches. Branches taper to 25 % of their base radius at the tip. |
| `gravity_bend` | number | yes | `-5..5` | | Pull downwards per metre. Positive values droop, negative values curve upwards. Typical values are 0.02–0.3. |
| `twist` | number | yes | `0..360` | | Rotation around the parent from one child to the next, in degrees. `137.5` (the golden angle) gives natural spiral spacing. `180` gives alternate (left and right) branching. |
| `wander` | number | no | `0..180` | `0` | Random meandering, in degrees per metre. |
| `curve` | number | no | `0..90` | `0` | Steady bend in a random direction, in degrees per metre. |
| `twist_jitter` | number | no | `0..180` | `20` | Random variation of each child's twist, ± degrees. |
| `angle_jitter` | number | no | `0..1` | `0.15` | Random variation of `angle`, as a ± fraction. |
| `length_jitter` | number | no | `0..1` | `0.15` | Random variation of the length, as a ± fraction. |
| `gnarl` | object | no | | none | Small kinks. See [`gnarl`](#gnarl). |
| `bare` | object | no | | none | Shortens branches low on the tree and keeps them free of leaves. See [`bare`](#bare). |

Each child's position along the parent is also jittered by up to ±40 % of the even spacing. Children shorter than 5 cm are skipped.

On the first level, `count` applies to each leader:

- **Without a fork or stems:** the trunk gets `count` children.
- **With `stems`:** each stem gets `count` children.
- **With a `fork`:** the main trunk gets `count` children over its whole length. The second leader gets extra children, in proportion to how much of its path lies between `start` and 97 % of the combined trunk-and-leader length. Both leaders end up with the same branch density.

### `bare`

Models dead or shaded lower branches: short, and without leaves.

| Key | Type | Range | Description |
|---|---|---|---|
| `below` | number | `0..1` | Branches of this level that start below this fraction of the tree height are bare. |
| `length` | number | `0.01..1` | Length multiplier for bare branches. |

A branch is "bare" by where it starts. When `bare` is set on the twig level, those twigs get no leaf cards. When it is set on a lower level, the branches are shortened, but their children still grow and may carry cards.

```json
{"count": 40, "start": 0.08, "angle": 85.0, "length_ratio": 0.35, "radius_ratio": 0.3, "gravity_bend": 0.12, "twist": 137.5,
 "bare": {"below": 0.15, "length": 0.4}}
```

---

## `crown`

The crown envelope controls how long the **first-level** branches are at each height. That gives the tree its silhouette.

| Key | Type | Description |
|---|---|---|
| `profile` | list of `[height_fraction, width_fraction]` pairs, at least 2 | Height fraction within `0..1`, which must not decrease from one point to the next. Width fraction within `0..2`. |

For each first-level branch, treegen takes the height fraction where it starts, interpolates the width linearly between profile points, and multiplies the branch length by it. Below the first point the first width is used, and above the last point the last width.

```
"profile": [[0.0, 0.0], [0.28, 0.0], [0.35, 0.75], [0.6, 1.0], [0.85, 0.7], [1.0, 0.25]]

height
 1.0 ┤ ▪                 width 0.25
0.85 ┤ ▪▪▪▪▪▪▪           width 0.7
 0.6 ┤ ▪▪▪▪▪▪▪▪▪▪        width 1.0  (widest)
0.35 ┤ ▪▪▪▪▪▪▪▪          width 0.75
0.28 ┤                   width 0    (clear trunk below this)
 0.0 ┤
```

Common shapes:

| Shape | Profile |
|---|---|
| Round broadleaf | `[[0,0],[0.3,0],[0.4,0.8],[0.65,1],[0.9,0.6],[1,0.2]]` |
| Cone (conifer) | `[[0,1],[0.1,1],[0.5,0.65],[0.9,0.2],[1,0.05]]` |
| Column | `[[0,0],[0.2,0],[0.25,0.5],[0.9,0.5],[1,0.2]]` |
| Vase | `[[0,0],[0.3,0],[0.4,0.4],[0.9,1],[1,0.9]]` |

---

## `leaf_cards`

| Key | Type | Required | Range | Default | Description |
|---|---|---|---|---|---|
| `width` | number | yes | `0.01..5` | | Card width in metres (±20 % random per card). |
| `height` | number | yes | `0.01..5` | | Card height in metres, from the twig outwards. It gets the same random scale as the width. |
| `per_metre` | number | yes | `0..200` | | Cards per metre of twig. Every twig gets at least one card unless this is `0`. |
| `tilt` | number | yes | `0..180` | | Angle between the card and the twig direction, in degrees (±15° random). `0` lays the card along the twig. `90` stands it out sideways. |
| `atlas_grid` | integer | yes | `2` or `4` | | Card atlas grid size: 2 × 2 or 4 × 4 cells. Each card picks a random cell. |
| `keep_on_dropped_branches` | bool | no | | `false` | When lower LODs drop a branch, keep its cards anyway. This preserves foliage volume on lean LODs. |
| `lod_scales` | list of 4 numbers | no | `0.1..4` each | all `1.0` | Card size multiplier per LOD. Values above 1 on far LODs make up for having fewer cards. |
| `hang` | bool | no | | `false` | Make every card hang downwards from its twig, as in weeping or drooping foliage. |

Each card is also rolled to a random angle around its twig.

```json
"leaf_cards": {"width": 0.55, "height": 0.6, "per_metre": 12.0, "tilt": 40.0, "atlas_grid": 4,
               "lod_scales": [1.0, 1.15, 1.4, 1.8]}
```

---

## `uv`

| Key | Type | Required | Range | Default | Description |
|---|---|---|---|---|---|
| `bark_around` | number | yes | `0.01..100` | | How many times the bark texture repeats around each tube. |
| `bark_along` | number | yes | `0.01..100` | | Bark texture repeats per metre along the branch. |
| `card` | number | yes | `0.01..1` | | Fraction of an atlas cell's **height** that a card samples, centred in the cell. Below 1 leaves a margin against bleeding. |
| `card_width` | number | no | `0.01..1` | same as `card` | Fraction of an atlas cell's **width** that a card samples. |
| `branch_bark` | object | no | | none | Maps branches into a strip of the bark texture. See [`branch_bark`](#branch_bark). |

### `branch_bark`

Use a different part of the bark texture for branches than for the trunk, for example smoother young bark.

| Key | Type | Range | Description |
|---|---|---|---|
| `u` | `[min, max]` | each `0..1`, `max > min` | Horizontal strip of the bark texture used by every non-trunk branch. The branch maps its full circumference once into this strip. |
| `along` | number | `0.01..100` | Repeats per metre along branches, replacing `bark_along` for branches. |

```json
"uv": {"bark_around": 1.0, "bark_along": 0.4, "card": 0.9,
       "branch_bark": {"u": [0.75, 1.0], "along": 0.8}}
```

With this setting, lay out the bark texture with trunk bark in U 0–0.75 and branch bark in U 0.75–1. Keep in mind that the trunk still wraps U 0–`bark_around` across the whole texture.

---

## Seeds and determinism

The same parameter file and the same seed always produce the same tree, on any machine. The seed drives:

- the height, the trunk lean and every branch's jitter (`Random(seed)`);
- card placement, rotation, size and atlas cell (`Random(seed XOR 0x5EED)`).

Card placement uses its own random stream. Changing `leaf_cards` therefore doesn't change the branch structure, and changing branch parameters changes the cards only where the twigs moved.

## Fixed values

Some generator values are deliberately not species parameters. They are generic, and live in `src/treegen/constants.py`:

| Constant | Value | Meaning |
|---|---|---|
| `SKELETON_NODE_SPACING` | 0.25 m | Distance between skeleton nodes. |
| `TRUNK_FLARE_EXTENT` | 0.08 | Fraction of the trunk the flare covers. |
| `TRUNK_LEAN_MAX_DEGREES` | 3 | Maximum random trunk lean. |
| `BRANCH_TIP_RADIUS_FRACTION` | 0.25 | Branch tip radius relative to its base. |
| `BRANCH_END_FRACTION` | 0.97 | Children stop at this fraction of the parent. |
| `BRANCH_POSITION_JITTER` | 0.4 | Child spacing jitter. |
| `MIN_BRANCH_LENGTH` | 0.05 m | Shorter children are skipped. |
| `WANDER_PERSISTENCE` | 0.8 | How much of the previous wander deflection carries on. |
| `CARD_POSITION_JITTER` / `CARD_SIZE_JITTER_FRACTION` / `CARD_TILT_JITTER_DEGREES` | 0.4 / 0.2 / 15 | Card randomness. |
| `MAX_CARD_TRIANGLE_SHARE` | 0.7 | Cards may use at most 70 % of a LOD's triangles. |
| `LOD_RING_SEGMENTS` | 10, 7, 5, 4 | Sides of the trunk tube per LOD. |
| `LOD_SEGMENTS_PER_METRE` | 1.5, 0.75, 0.4, 0.2 | Tube rings per metre per LOD. |
| `LOD_CARD_DENSITY` | 1.0, 0.7, 0.5, 0.35 | Fraction of cards that are candidates per LOD. |
