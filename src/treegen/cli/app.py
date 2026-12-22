from pathlib import Path
from typing import Annotated, NoReturn

import typer

from treegen.constants import BLENDER_PATH_ENVIRONMENT_VARIABLE, DEFAULT_TREE_SEED, ERROR_EXIT_CODE
from treegen.services.build.blender_launcher import BlenderLaunchError, create_blender_launcher
from treegen.services.build.build_request import BuildRequestError, BuildRequestValidator
from treegen.services.generation.tree_generator import create_tree_generator
from treegen.services.imaging.png_reader import PngReadError
from treegen.services.imaging.side_by_side import SideBySideError
from treegen.services.lod.lod_reducer import LodBudgetError
from treegen.services.review.lod_report import create_lod_report_formatter
from treegen.services.review.round_sheet import create_round_sheet_builder
from treegen.services.review.silhouette_score import SilhouetteScoreError, create_silhouette_scorer
from treegen.services.species.species_folder import SpeciesFolder
from treegen.services.species.species_parameter_reader import SpeciesParameterError, SpeciesParameterReader

app = typer.Typer(no_args_is_help=True, add_completion=False)


def fail(error: Exception) -> NoReturn:
    typer.echo(f"error: {error}", err=True)
    raise typer.Exit(ERROR_EXIT_CODE)


@app.command(help="Build a species into FBX files with Blender.")
def build(
    species_dir: Annotated[Path, typer.Option(help="Species folder holding <species>.json")],
    blender: Annotated[
        Path | None,
        typer.Option(envvar=BLENDER_PATH_ENVIRONMENT_VARIABLE, help="Blender executable"),
    ] = None,
    seed: Annotated[int, typer.Option(help="Tree seed, ignored with --from-blend")] = DEFAULT_TREE_SEED,
    from_blend: Annotated[bool, typer.Option(help="Read the skeleton curves from the species .blend")] = False,
) -> None:
    try:
        request = BuildRequestValidator().validate(species_dir, seed, from_blend)
        exit_code = create_blender_launcher().launch(blender, request)
    except (BuildRequestError, BlenderLaunchError) as error:
        fail(error)
    raise typer.Exit(exit_code)


@app.command(help="Print the triangle counts and card share of each LOD.")
def report(
    species: Annotated[Path, typer.Argument(help="Species parameter JSON file")],
    seed: Annotated[int, typer.Option(help="Tree seed")] = DEFAULT_TREE_SEED,
) -> None:
    try:
        parameters = SpeciesParameterReader().read_file(species)
        generation = create_tree_generator().generate(parameters, seed)
    except (SpeciesParameterError, LodBudgetError, OSError) as error:
        fail(error)
    typer.echo(create_lod_report_formatter().format(parameters, generation))


@app.command(name="round-sheet", help="Put each render next to its reference render.")
def round_sheet(
    species_dir: Annotated[Path, typer.Option(help="Species folder holding the Reference renders")],
    renders: Annotated[Path, typer.Option(help="Folder of renders named like the reference views")],
    out: Annotated[Path, typer.Option(help="Folder for the side-by-side PNGs")],
) -> None:
    try:
        written = create_round_sheet_builder().build(SpeciesFolder(species_dir), renders, out)
    except (PngReadError, SideBySideError, OSError) as error:
        fail(error)
    for path in written:
        typer.echo(f"wrote {path}")


@app.command(name="silhouette-score", help="Score the render silhouettes against the reference masks.")
def silhouette_score(
    species_dir: Annotated[Path, typer.Option(help="Species folder holding the Reference masks")],
    renders: Annotated[Path, typer.Option(help="Folder of masks named like the reference masks")],
) -> None:
    try:
        scores = create_silhouette_scorer().score(SpeciesFolder(species_dir), renders)
    except (PngReadError, SilhouetteScoreError, OSError) as error:
        fail(error)
    for score in scores:
        typer.echo(f"{score.view} IoU {score.iou:.3f}")
