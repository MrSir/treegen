# Reference Review

When you match a tree to a real species or to concept art, it helps to see your result right next to the target. `treegen round-sheet` does the pairing. You keep reference images in the species folder and render your tree from the same views. It then writes one side-by-side image per view.

## Setup

Put the reference images in `Reference/`, one PNG per view:

```
Oak/
  oak.json
  Reference/
    front.png
    side.png
    top.png
```

Render your tree from the same views into any folder, **using the same file names**:

```
renders/oak/
  front.png
  side.png
  top.png
  closeup.png      no reference, so it is skipped
```

You can render with any tool, for example the LOD view file in Blender (`Oak_LODs.blend`) or an engine screenshot. treegen doesn't render these images itself.

## Run

```bash
poetry run treegen round-sheet --species-dir ~/Trees/Oak --renders ~/renders/oak --out ~/renders/oak_sheets
```

```
wrote /home/me/renders/oak_sheets/front.png
wrote /home/me/renders/oak_sheets/side.png
wrote /home/me/renders/oak_sheets/top.png
```

Each output image has the **reference on the left**, an 8-pixel white gap, and **your render on the right**:

```
┌───────────────┬─┬───────────────┐
│               │ │               │
│   reference   │ │    render     │
│               │ │               │
└───────────────┴─┴───────────────┘
```

Renders are processed in alphabetical order. Renders without a matching reference are skipped silently. The output folder is created if needed, and existing sheets with the same names are overwritten.

## Silhouette score

A reference folder can also hold mask images, black where the tree is and white elsewhere, named `<view>_mask.png`. Put your own masks with the same names in the renders folder, and `treegen silhouette-score` prints how much each pair overlaps:

```bash
poetry run treegen silhouette-score --species-dir ~/Trees/Oak --renders ~/renders/oak
```

```
structure_front IoU 0.812
```

1.000 means identical silhouettes and 0.000 means no overlap. Orthographic, wood-only views compare the branch structure best. See [CLI Reference](CLI-Reference#treegen-silhouette-score) for the errors.

## Image requirements

treegen reads PNGs with its own small decoder, so that the core has no image library dependency. It supports:

| Property | Supported |
|---|---|
| Bit depth | 8 bits per channel |
| Colour | RGB or RGBA (greyscale is read but rejected for sheets) |
| Interlacing | Not interlaced |
| Size | The reference and the render must have the **same height**. Widths may differ. |

Not supported: 16-bit PNGs, palette (indexed) PNGs, grey + alpha, and interlaced (Adam7) PNGs. Most image editors and Blender's default PNG output (8-bit RGB or RGBA) work. If you get `unsupported PNG: bit depth 16, …`, re-save the image as 8-bit.

The alpha channel is dropped, and the output is always 8-bit RGB.

## Errors

| Message | Fix |
|---|---|
| `error: images have different heights: 1024 and 1080` | Render at the reference image's height. |
| `error: both images need colour channels` | One of the images is greyscale. Save it as RGB. |
| `error: unsupported PNG: bit depth 16, colour type 2, interlace 0` | Save as 8-bit, non-interlaced. |
| `error: not a PNG file` | The file has a `.png` name but isn't a PNG. |
