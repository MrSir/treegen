# Game Integration

treegen is meant to live inside a game repository as a **git submodule**. The game owns its species data. treegen owns the code.

## Rules

- treegen sits at `tools/treegen` in the game repository.
- Species folders, textures and reference renders stay in the game repository, **never** in treegen.
- treegen never assumes where game data lives. Every path is passed on the command line.

## Add the submodule

From the game repository root:

```bash
git submodule add <treegen repository url> tools/treegen
git submodule update --init
poetry -P tools/treegen install
```

Teammates cloning the game repository run:

```bash
git clone --recurse-submodules <game repository url>
poetry -P tools/treegen install
```

## Suggested layout

```
MyGame/
  tools/
    treegen/                  submodule
  Art/
    Trees/
      Oak/
        oak.json
        Oak.blend
        Textures/
          T_Tree_Oak_Bark_C.png
          …
        Reference/
          front.png
        Export/               build output, imported into the engine
      Birch/
        birch.json
        …
```

Any layout works, because you pass `--species-dir`.

## Running from the game repository

```bash
export BLENDER_PATH=/path/to/blender

poetry -P tools/treegen run treegen report Art/Trees/Oak/oak.json
poetry -P tools/treegen run treegen build --species-dir Art/Trees/Oak --seed 7
```

`-P` (`--project`, Poetry 2.0+) runs treegen's environment without leaving your current directory, so relative paths are resolved against it. `-C` would change the working directory to `tools/treegen` as well. The species folder is turned into an absolute path before Blender starts.

### Building every species

A small script in the game repository can rebuild all trees. In bash:

```bash
#!/usr/bin/env bash
set -euo pipefail
for species in Art/Trees/*/; do
  poetry -P tools/treegen run treegen build --species-dir "$species" --from-blend \
    || poetry -P tools/treegen run treegen build --species-dir "$species"
done
```

This uses `--from-blend` where a species `.blend` exists, so hand edits are kept. It falls back to a fresh build otherwise (the build fails at once, before Blender starts, when the `.blend` is missing). Note that this also falls back on any other `--from-blend` error.

A stricter version that pins one seed per species could read the seeds from a file in the game repository.

### Checking budgets in CI

`report` needs neither Blender nor a GPU, so you can run it on every pull request in the game repository. It fails when a parameter file is invalid or a budget can't be met:

```yaml
- run: pipx install poetry
- run: poetry -P tools/treegen install
- run: |
    for f in Art/Trees/*/*.json; do
      poetry -P tools/treegen run treegen report "$f" | tee -a tree-report.txt
    done
```

`OVER BUDGET` rows don't fail the command. To make them fail CI, add `! grep -q "OVER BUDGET" tree-report.txt`.

## Updating treegen

```bash
cd tools/treegen
git pull origin main
poetry install
cd ../..
git add tools/treegen
git commit -m "Update treegen"
```

The game repository records which treegen commit it uses, so every teammate and CI machine builds with the same version.

## Importing into Unreal Engine

The names follow Unreal's conventions (`SM_` for static meshes, `T_` for textures), so the assets can go straight into a content folder.

### LOD meshes

You can import the four LODs as a single static mesh with LODs:

1. Import `SM_Tree_<Species>_LOD0.fbx` as a Static Mesh.
2. In the Static Mesh editor, use **LOD Import ▸ Import LOD Level 1/2/3** with the `LOD1`–`LOD3` files.
3. Set the LOD screen sizes to match your budgets.

Import options:

- **Normals:** *Import Normals*. treegen writes custom normals, and you should keep them.
- **Vertex colour:** *Replace*. This keeps the `WindWeight` values in the vertex colour.
- **Materials:** two slots, `Bark` and `Cards`. Assign your bark material and a two-sided masked foliage material.

### Billboard

Import `SM_Tree_<Species>_Billboard.fbx` and the two `T_Tree_<Species>_Billboard_*` textures. The normal map is already in DirectX convention, so leave **Flip Green Channel** off. Use a two-sided masked material that takes its opacity from the alpha of `_C`. Add the billboard as the last LOD, or use it as an HLOD or impostor proxy.

### Wind

In the foliage material, read the vertex colour (R channel) as the sway weight: 0 at the card base and 1 at the tip. Multiply your wind offset (for example *SimpleGrassWind*'s World Position Offset) by it.

### Coordinates and scale

treegen works in metres, Z up, with the tree base at the pivot. The export uses Blender's default FBX unit and axis settings, and those normally import into Unreal at real-world size with a uniform import scale of 1.0. Check the height of your first imported tree against a known reference, such as the mannequin.

## Other engines

The FBX files are standard. Any engine that reads FBX with custom normals, one UV set and vertex colours can use them. Map the slots and the wind weight as described above.
