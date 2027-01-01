import json
from pathlib import Path

from seattle_schools_dashboard.nces import (
    METRIC_DEFINITIONS, RETIRED_SCHOOL_IDS, build_dashboard_payload, utc_timestamp,
)
from seattle_schools_dashboard.ospi import (
    EL_SAVED_YEARS, NEW_FIELDS, OSPI_FIELDS, fetch_new_metrics, fetch_ospi_metrics, merge_metrics,
)


def restore_saved_el(records: list[dict], data_path: Path) -> None:
    """Carry over English learner values for the years OSPI's current files get wrong."""
    if not data_path.exists():
        return
    saved = {
        (RETIRED_SCHOOL_IDS.get(r["school_id"], r["school_id"]), r["year"]): r.get("english_learner_share")
        for r in json.loads(data_path.read_text(encoding="utf-8"))["records"]
        if r["year"] in EL_SAVED_YEARS
    }
    for record in records:
        if record["year"] in EL_SAVED_YEARS:
            record["english_learner_share"] = saved.get((record["school_id"], record["year"]))


def build_site(project_root: Path) -> None:
    site_dir = project_root / "site"
    site_dir.mkdir(parents=True, exist_ok=True)

    nces_payload = build_dashboard_payload(project_root)
    schools = nces_payload["schools"]
    ospi_metrics = fetch_ospi_metrics(schools, project_root=project_root)
    ospi_assessment_pulled_at = utc_timestamp()
    new_metrics  = fetch_new_metrics(schools, project_root=project_root)
    ospi_new_metrics_pulled_at = utc_timestamp()

    records = nces_payload["records"]
    restore_saved_el(records, site_dir / "dashboard-data.json")
    merge_metrics(records, ospi_metrics, OSPI_FIELDS)
    merge_metrics(records, new_metrics, NEW_FIELDS)

    initial_school_ids = nces_payload.pop("initial_school_ids")

    dashboard_payload = {
        **nces_payload,
        "title": "Seattle Area School Dashboard",
        "subtitle": f"Real NCES CCD build, {nces_payload['years'][0]} through {nces_payload['years'][-1]}.",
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
