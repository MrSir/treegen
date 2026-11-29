from treegen.constants import MAX_CARD_TRIANGLE_SHARE
from treegen.services.generation.tree_generator import TreeGeneration
from treegen.services.lod.card_coverage import CardCoverage, CardCoverageMeasure, create_card_coverage_measure
from treegen.services.meshing.mesh_data import TreeMeshData
from treegen.services.species.species_parameters import SpeciesParameters


class LodReportFormatter:
    def __init__(self, coverage_measure: CardCoverageMeasure) -> None:
        self._coverage_measure = coverage_measure

    def format(self, parameters: SpeciesParameters, generation: TreeGeneration) -> str:
        coverages = self._coverage_measure.measure(generation.lods)
        lines = [
            f"{parameters.name}, height {generation.skeleton.height():.2f} m, "
            f"{len(generation.skeleton.branches())} branches, "
            f"crown side silhouette {coverages[0].silhouette_area:.1f} m2",
            f"{'LOD':<5}{'triangles':>11}{'budget':>9}{'bark':>8}{'cards':>8}{'card share':>12}{'branches':>10}"
            f"{'card m2':>10}{'x silh.':>9}{'budget':>8}  status",
        ]
        for lod, budget, coverage in zip(generation.lods, parameters.lod_budgets, coverages, strict=False):
            lines.append(self._lod_line(lod, budget, coverage, parameters.card_area_budget(lod.lod)))
        return "\n".join(lines)

    def _lod_line(self, lod: TreeMeshData, budget: int, coverage: CardCoverage, area_budget: float | None) -> str:
        return (
            f"{'LOD' + str(lod.lod):<5}{lod.triangle_count:>11}{budget:>9}{lod.bark_triangle_count:>8}"
            f"{lod.card_triangle_count:>8}{lod.card_share:>11.1%} {len(lod.branch_ids):>10}"
            f"{coverage.area:>10.1f}{coverage.silhouette_ratio:>8.2f}x{self._area_budget_text(area_budget):>8}  "
            f"{self._status(lod, budget, coverage, area_budget)}"
        )

    @staticmethod
    def _area_budget_text(area_budget: float | None) -> str:
        if area_budget is None:
            return "-"
        return f"{area_budget:.1f}x"

    @staticmethod
    def _status(lod: TreeMeshData, budget: int, coverage: CardCoverage, area_budget: float | None) -> str:
        if LodReportFormatter.is_within_budget(lod, budget, coverage, area_budget):
            return "within budget"
        return "OVER BUDGET"

    @staticmethod
    def is_within_budget(lod: TreeMeshData, budget: int, coverage: CardCoverage, area_budget: float | None) -> bool:
        return (
            lod.triangle_count <= budget
            and lod.card_share <= MAX_CARD_TRIANGLE_SHARE
            and (area_budget is None or coverage.silhouette_ratio <= area_budget)
        )


def create_lod_report_formatter() -> LodReportFormatter:
    return LodReportFormatter(create_card_coverage_measure())
