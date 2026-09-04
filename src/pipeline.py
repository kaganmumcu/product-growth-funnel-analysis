"""Run the complete dependency-free analysis pipeline."""

from __future__ import annotations

import json
from pathlib import Path

from src.analyze import build_results
from src.build_report import build_artifact
from src.charts import build_all_charts


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    results = build_results(
        project_root / "data" / "demo_product_growth.csv",
        project_root / "sql" / "analysis.sql",
    )

    results_path = project_root / "results" / "analysis_results.json"
    results_path.parent.mkdir(parents=True, exist_ok=True)
    results_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    chart_paths = build_all_charts(results, project_root / "outputs" / "charts")

    artifact_path = project_root / "report" / "artifact.json"
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    artifact_path.write_text(
        json.dumps(build_artifact(results), indent=2), encoding="utf-8"
    )

    print(f"Validated {results['data_quality']['row_count']} source rows")
    print(f"Saved {results_path.relative_to(project_root)}")
    for path in chart_paths:
        print(f"Saved {path.relative_to(project_root)}")
    print(f"Saved {artifact_path.relative_to(project_root)}")


if __name__ == "__main__":
    main()
