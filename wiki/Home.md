# treegen

treegen generates low-poly trees for real-time games from a single species parameter file. One build produces:

- **Four LOD meshes** (`LOD0` to `LOD3`). Each is made of trunk and branch tubes plus leaf cards, and each stays under its own triangle budget.
- **A billboard mesh** with baked colour and normal textures, for the farthest distances.
- **A species `.blend` file** that holds the branch skeleton as editable curves. You can reshape the tree by hand and rebuild from it.
- **A LOD view `.blend` file** that shows the four LODs side by side with your textures applied, for review.

Meshes are exported as FBX through headless Blender, so they import directly into Unreal Engine or any other engine that reads FBX.

```
species.json  ──►  treegen build  ──►  SM_Tree_Oak_LOD0.fbx … LOD3.fbx
                    (Blender,          SM_Tree_Oak_Billboard.fbx
                     headless)         T_Tree_Oak_Billboard_C.png / _N.png
                                       Oak.blend, Oak_LODs.blend
```

treegen is a generic tool. A game includes it as a git submodule and keeps its own species data (species folders, textures, reference renders) in the game repository. treegen never stores game data and never refers to a path inside a game repository. Every path is passed in as an argument.

## Where to start

| If you want to… | Read |
|---|---|
| Install treegen and Blender | [Installation](Installation) |
| Build your first tree in five minutes | [Quick Start](Quick-Start) |
| Look up a command or an option | [CLI Reference](CLI-Reference) |
| Set up a species folder and its textures | [Species Folder](Species-Folder) |
| Look up every species parameter | [Species Parameters](Species-Parameters) |
| Start from a working species file | [Species Recipes](Species-Recipes) |
| Understand what happens during a build | [How It Works](How-It-Works) |
| Tune triangle budgets and LODs | [LOD System](LOD-System) |
| Know what ends up in the FBX files | [Output Assets](Output-Assets) |
| Reshape a tree by hand in Blender | [Editing in Blender](Editing-in-Blender) |
| Compare renders with reference images | [Reference Review](Reference-Review) |
| Wire treegen into a game repository | [Game Integration](Game-Integration) |
| Fix an error message | [Troubleshooting](Troubleshooting) |
| Work on treegen itself | [Architecture](Architecture), [Development](Development) |

## Commands at a glance

```bash
# Check triangle counts without Blender
poetry run treegen report examples/example_broadleaf.json

# Build the FBX files with Blender
poetry run treegen build --species-dir /path/to/Trees/Oak --blender /path/to/blender

# Rebuild after editing the skeleton curves in Oak.blend
poetry run treegen build --species-dir /path/to/Trees/Oak --from-blend

# Put your renders next to reference images
poetry run treegen round-sheet --species-dir /path/to/Trees/Oak --renders ./renders --out ./sheets
```

## Dependencies at a glance

| Dependency | Needed for | Version |
|---|---|---|
| Python | Everything | 3.14 (`>=3.14.10,<3.15`) |
| Poetry | Installing and running treegen | 2.x |
| Typer | The command-line interface | `^0.29.3` (installed by Poetry) |
| Blender | `treegen build` only | 5.0 or newer (see [Installation](Installation#blender)) |

The tree generator itself has no third-party dependencies. `report` and `round-sheet` run without Blender.
