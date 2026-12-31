import json
from pathlib import Path

from seattle_schools_dashboard.nces import METRIC_DEFINITIONS, build_dashboard_payload, utc_timestamp
from seattle_schools_dashboard.ospi import fetch_new_metrics, fetch_ospi_metrics


def build_site(project_root: Path) -> None:
    site_dir = project_root / "site"
    site_dir.mkdir(parents=True, exist_ok=True)

    nces_payload = build_dashboard_payload(project_root)
    schools = nces_payload["schools"]
    ospi_metrics = fetch_ospi_metrics(schools, project_root=project_root)
    ospi_assessment_pulled_at = utc_timestamp()
    new_metrics  = fetch_new_metrics(schools, project_root=project_root)
    ospi_new_metrics_pulled_at = utc_timestamp()

    for record in nces_payload["records"]:
        key = (record["school_id"], record["year"])
        match     = ospi_metrics.get(key, {})
        new_match = new_metrics.get(key, {})
        record["ela_proficiency_rate"]          = match.get("ela_proficiency_rate")
        record["math_proficiency_rate"]         = match.get("math_proficiency_rate")
        record["four_year_grad_rate"]           = match.get("four_year_grad_rate")
        record["ela_growth_percentile"]         = match.get("ela_growth_percentile")
        record["math_growth_percentile"]        = match.get("math_growth_percentile")
        record["chronic_absentee_rate"]         = new_match.get("chronic_absentee_rate")
        record["suspension_rate"]               = new_match.get("suspension_rate")
        record["english_learner_share"]         = new_match.get("english_learner_share")

    initial_school_ids = nces_payload.pop("initial_school_ids")

    dashboard_payload = {
        **nces_payload,
        "title": "Seattle Area School Dashboard",
        "subtitle": "Real NCES CCD build using the ten latest school-year releases from 2015-2016 through 2024-2025.",
        "metrics": METRIC_DEFINITIONS,
        "source_pulled_at": {
            "nces": nces_payload["generated_at"],
            "ospi_assessment": ospi_assessment_pulled_at,
            "ospi_new_metrics": ospi_new_metrics_pulled_at,
        },
        "initial_state": {
            "selected_school_ids": initial_school_ids,
            "metric_key": "enrollment",
            "start_year": nces_payload["years"][0],
            "end_year":   nces_payload["years"][-1],
        },
    }

    (site_dir / "dashboard-data.json").write_text(
        json.dumps(dashboard_payload, indent=2),
        encoding="utf-8",
    )
