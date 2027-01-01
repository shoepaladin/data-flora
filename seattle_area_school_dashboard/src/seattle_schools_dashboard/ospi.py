from __future__ import annotations

import csv
import io
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

from seattle_schools_dashboard.config import TARGET_DISTRICT_NAME_MAP


ASSESSMENT_DATASETS = [
    ("2017-18", "https://data.wa.gov/resource/6jyb-uegt.csv"),
    ("2018-19", "https://data.wa.gov/resource/4h5k-di3v.csv"),
    ("2020-21", "https://data.wa.gov/resource/5ch8-ymne.csv"),
    ("2021-22 onward", "https://data.wa.gov/resource/9fjj-2374.csv"),
]

# Chronic Absenteeism — OSPI Report Card SQSS (School Quality & Student Success).
# Each dataset covers one school year; resource IDs confirmed from data.wa.gov.
CHRONIC_ABSENTEEISM_DATASETS: list[tuple[str, str]] = [
    ("2021-22", "https://data.wa.gov/resource/tfs4-sdfn.csv"),
    ("2022-23", "https://data.wa.gov/resource/hs5t-6yez.csv"),
    ("2023-24", "https://data.wa.gov/resource/q9gf-prrp.csv"),
    ("2024-25", "https://data.wa.gov/resource/f7j6-nk2h.csv"),
    ("2025-26", "https://data.wa.gov/resource/5pzm-ence.csv"),
]

# Discipline — short-term out-of-school suspension rate (OSPI Report Card Discipline).
DISCIPLINE_DATASETS = [
    # 2022-23 resource ID not yet confirmed; add when found
    ("2023-24", "https://data.wa.gov/resource/sm68-769y.csv"),
    ("2024-25", "https://data.wa.gov/resource/c9tq-ntbq.csv"),
]

# English Learner share — OSPI Report Card Enrollment, filtered to EL student group.
# Enrollment datasets have one row per school/student-group combination.
ENGLISH_LEARNER_DATASETS: list[tuple[str, str]] = [
    # 2022-23 (dij7-mbxg) and 2023-24 (q4ba-s3jc) are left out on purpose: see EL_SAVED_YEARS
    ("2024-25", "https://data.wa.gov/resource/2rwv-gs2e.csv"),
    ("2025-26", "https://data.wa.gov/resource/wvqy-yp3m.csv"),
]

# OSPI's December 2026 repost of these years shows 0 learners at dozens of schools that had
# many (Stevenson Elementary: 52% to 0). Keep the values already in dashboard-data.json.
EL_SAVED_YEARS = ("2022-2023", "2023-2024")

# Record fields filled by fetch_ospi_metrics and fetch_new_metrics
OSPI_FIELDS = (
    "ela_proficiency_rate", "math_proficiency_rate",
    "ela_participation_rate", "math_participation_rate",
    "four_year_grad_rate", "ela_growth_percentile", "math_growth_percentile",
)
NEW_FIELDS = ("chronic_absentee_rate", "suspension_rate", "english_learner_share")

# Non-English home language — % of students speaking a language other than English at home.
# NOTE: The OSPI language dataset (g4qj-yi5j) is district-level only (no school name).
# This metric is not surfaced in the dashboard; kept here for reference only.
# LANGUAGE_DATASETS = [
#     ("2024-25", "https://data.wa.gov/resource/g4qj-yi5j.csv"),
# ]

GRADUATION_DATASETS = [
    ("2018-19", "https://data.wa.gov/resource/6iji-4nux.csv"),
    ("2019-20", "https://data.wa.gov/resource/gges-4vcv.csv"),
    ("2020-21", "https://data.wa.gov/resource/rrud-rd4u.csv"),
    ("2021-22", "https://data.wa.gov/resource/i23g-ymbg.csv"),
    ("2022-23", "https://data.wa.gov/resource/kigx-4b2d.csv"),
    ("2023-24", "https://data.wa.gov/resource/76iv-8ed4.csv"),
    ("2024-25", "https://data.wa.gov/resource/isxb-523t.csv"),
    ("2025-26", "https://data.wa.gov/resource/j8mi-eris.csv"),
]

# Student Growth Percentile datasets — median SGP at school/subject/All-Grades level.
# Not available 2019-20 through 2021-22 (COVID cancelled testing / OSPI stopped publishing).
SGP_DATASETS = [
    ("2017-18", "https://data.wa.gov/resource/ekki-gi8u.csv"),
    ("2018-19", "https://data.wa.gov/resource/uj4q-wr8d.csv"),
    ("2022-23", "https://data.wa.gov/resource/jum2-3mgi.csv"),
    ("2023-24", "https://data.wa.gov/resource/cxts-amj6.csv"),
    ("2024-25", "https://data.wa.gov/resource/hv7j-ib7g.csv"),
    ("2025-26", "https://data.wa.gov/resource/248z-p6jd.csv"),
]

_SOCRATA_LIMIT = "?$limit=5000000"

# Canonical district names used as filter (values from TARGET_DISTRICT_NAME_MAP)
_TARGET_DISTRICTS = set(TARGET_DISTRICT_NAME_MAP.values())

# Generic words removed from token comparison so only distinctive words drive the match.
# The exact (primary) join is unaffected; stop words only filter the fallback scoring.
_STOP_WORDS = frozenset({
    "school", "schools", "academy", "academies",
    "community", "elementary", "middle", "high", "junior",
    "senior", "primary", "secondary", "stem", "steam",
    "the", "a", "an", "of", "at", "and", "for", "in",
})


def _norm_name(s: str) -> str:
    s = s.lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _parse_pct_string(raw: str | None) -> float | None:
    """Parse a proficiency string like '73.5%' or '0.4' into a 0-1 float.

    Returns None for suppressed/missing values.
    """
    if raw is None or raw.strip() in ("", "*", "NULL"):
        return None
    s = raw.strip()
    # Patterns like "Suppressed: N<10", "<10%"
    if "Suppressed" in s or s.startswith("<"):
        return None
    is_percent = s.endswith("%")
    s = s.rstrip("%")
    try:
        value = float(s)
    except ValueError:
        return None
    # A "%" suffix or a value over 1 means the 0-100 scale; normalise to 0-1.
    # The suffix matters below 1: "0.94%" is 0.0094, not 0.94.
    if is_percent or value > 1:
        return value / 100.0
    return value


def _parse_sgp(raw: str, datreason: str = "") -> int | None:
    """Parse a median SGP value into an integer 1–99, or None if suppressed."""
    if datreason and datreason.strip() not in ("", "NULL"):
        return None
    if raw is None or raw.strip() in ("", "*", "NULL", "N/A"):
        return None
    try:
        return round(float(raw))
    except ValueError:
        return None


def _put(entry: dict, key: str, value) -> None:
    """Store a value without letting a later empty row (e.g. a closed school) erase it."""
    if value is not None or key not in entry:
        entry[key] = value


def _proficiency_value(row: dict[str, str]) -> float | None:
    """OSPI's published share of *tested* students who met standard.

    Blank where OSPI withholds the score or publishes only a range.
    """
    return _parse_pct_string(row.get("percent_consistent_grade"))


_ASSESSMENT_WHERE = (
    "organizationlevel='School'"
    " AND studentgrouptype='All'"
    " AND gradelevel='All Grades'"
    " AND testadministration='SBAC'"  # Smarter Balanced; leaves out WA-AIM
)
_GRADUATION_WHERE = (
    "organizationlevel='School'"
    " AND studentgrouptype in('All','All Students')"
    " AND cohort='Four Year'"
)
# SGP uses 'AllStudents' (no space) unlike assessment which uses 'All'
_SGP_WHERE = (
    "organizationlevel='School'"
    " AND studentgrouptype='AllStudents'"
    " AND gradelevel='All Grades'"
)
_ABSENTEEISM_WHERE = (
    "organizationlevel='School'"
    " AND studentgrouptype='All Students'"
    " AND measure='Regular Attendance'"
    " AND gradelevel='All Grades'"
)
# Discipline: fetch all school rows without studentgrouptype filter — different year
# releases use 'All', 'All Students', or other values; filter to All rows in Python.
_SUSPENSION_LABEL = "Short-Term Out-of-School Suspension Rate"
_DISCIPLINE_WHERE = (
    "organizationlevel='School'"
    " AND student_group='All Students'"
    " AND gradelevel='All'"  # discipline data says 'All', not 'All Grades'
)
# Enrollment datasets are wide-format (one row per school/gradelevel, EL count is a column).
_ENROLLMENT_WHERE = "organizationlevel='School' AND gradelevel='All Grades'"


def _row_district_name(row: dict[str, str]) -> str:
    """Return the district name from a row, trying multiple column name variants."""
    for col in ("districtname", "district_name", "leaname", "organizationname", "agencyname"):
        val = row.get(col, "")
        if val:
            return val
    return ""


def _row_school_name(row: dict[str, str]) -> str:
    """Return the school name from a row, trying multiple column name variants."""
    for col in ("schoolname", "school_name", "organizationname", "institutionname"):
        val = row.get(col, "")
        if val:
            return val
    return ""


def _row_school_year(row: dict[str, str]) -> str:
    """Return the school year from a row, trying multiple column name variants."""
    for col in ("schoolyear", "school_year", "academicyear", "year"):
        val = row.get(col, "")
        if val:
            return val
    return ""


def _is_suspension_row(row: dict[str, str]) -> bool:
    """Return True if this discipline row is a short-term out-of-school suspension."""
    for col in ("datalabel", "disciplinearea", "actiontype", "indicator", "measure"):
        val = row.get(col, "")
        if val:
            return "short" in val.lower() and "suspension" in val.lower()
    # If no label column found, include the row (dataset may contain only suspension rows)
    return True


def _absenteeism_value(row: dict[str, str]) -> float | None:
    """Extract chronic absenteeism rate from a Regular Attendance SQSS row.

    OSPI SQSS reports Regular Attendance (% attending ≥90% of days) in the
    'percent' column. Chronic absenteeism = 1 - regular_attendance.
    """
    raw = row.get("percent")
    if raw is not None:
        v = _parse_pct_string(raw)
        return round(1.0 - v, 8) if v is not None else None
    for col in ("percentagevalue", "chronicabsenteeismrate", "percentageabsent",
                "chronicabsent", "percentchronic"):
        raw = row.get(col)
        if raw is not None:
            return _parse_pct_string(raw)
    return None


def _is_absenteeism_row(row: dict[str, str]) -> bool:
    """Return True if this SQSS row is the Regular Attendance (chronic absenteeism) measure."""
    for col in ("measure", "datalabel", "indicator", "sqssindicator"):
        val = row.get(col, "")
        if val:
            return "attendance" in val.lower() or "absent" in val.lower()
    return True


def _is_all_students_row(row: dict[str, str]) -> bool:
    """Return True if this row represents all students (not a subgroup)."""
    val = (row.get("studentgrouptype") or row.get("student_group") or "").lower().strip()
    return val in ("all", "all students", "total", "all student groups", "")


def _suspension_value(row: dict[str, str]) -> float | None:
    """Extract out-of-school suspension rate, trying multiple column name variants."""
    for col in ("disciplinerate", "percentagevalue", "suspensionrate", "datavalue", "rate", "percentvalue"):
        raw = row.get(col)
        if raw is not None:
            return _parse_pct_string(raw)
    value_cols = [k for k in row if any(t in k.lower() for t in ("percent", "rate", "suspend", "value", "discipline"))]
    if value_cols:
        print(f"  WARNING: discipline — unexpected columns, found: {value_cols[:8]}", file=sys.stderr)
    return None


def _is_el_row(row: dict[str, str]) -> bool:
    """Return True if this enrollment row is for English Learners."""
    val = row.get("studentgrouptype", "").lower().strip()
    return any(t in val for t in ("english language learner", "ell", "el ", "english learner"))


def _el_enrollment_count(row: dict[str, str]) -> int | None:
    """Extract EL enrollment count from an enrollment row."""
    for col in ("studentcount", "enrollmentcount", "count", "students", "numberofstudents"):
        raw = row.get(col)
        if raw is not None:
            try:
                return int(float(raw))
            except (ValueError, TypeError):
                return None
    return None


def _total_enrollment_count(row: dict[str, str]) -> int | None:
    """Extract total enrollment from an enrollment row (used when studentgrouptype=All)."""
    for col in ("studentcount", "enrollmentcount", "count", "totalenrollment", "enrollment"):
        raw = row.get(col)
        if raw is not None:
            try:
                v = int(float(raw))
                return v if v > 0 else None
            except (ValueError, TypeError):
                return None
    return None



def _fetch_csv(url: str, where: str = "") -> list[dict[str, str]]:
    """Download a dataset. Errors are not caught: carrying on would blank that data."""
    params = _SOCRATA_LIMIT
    if where:
        params += "&$where=" + urllib.parse.quote(where)
    full_url = url + params
    with urllib.request.urlopen(full_url, timeout=120) as resp:
        data = resp.read().decode("utf-8")
    return list(csv.DictReader(io.StringIO(data)))


# Renamed schools: OSPI keeps the old name on past years (same state school code).
_FORMER_NAMES = {
    ("snoqualmie valley", "snoqualmie parent partnership program"): "meadowbrook school",
    ("snoqualmie valley", "parent partnership program"): "meadowbrook school",
    ("bainbridge island", "capt charles wilkes elem school"): "halilts elementary school",
    ("seattle", "northgate elementary school"): "james baldwin elementary school",
    ("bellevue", "evergreen transition program"): "central educational services",
    ("bellevue", "career education options reengagement program"): "bellevue open doors reengagement",
}


def _match_name(s: str) -> str:
    """Normalised school name used for matching.

    OSPI writes "Renton High School" where NCES has "Renton Senior High School", and
    appends "(Closed after ...)" to schools that have since closed. Without this, the
    token fallback below can hand one school's row to a namesake (Renton Academy).
    """
    s = re.sub(r"\(closed[^)]*\)", " ", s, flags=re.IGNORECASE)
    return re.sub(r"\bsenior high\b", "high", _norm_name(s))


def _build_name_index(
    schools: list[dict],
) -> tuple[dict[tuple[str, str], str], dict[str, list[tuple[str, str, str]]]]:
    """Return (exact_index, district_tokens_index).

    exact_index: (norm_district, norm_school) -> school_id
    district_tokens_index: norm_district -> [(school_id, norm_name, tokens_frozenset)]
    """
    exact: dict[tuple[str, str], str] = {}
    by_district: dict[str, list[tuple[str, str, frozenset]]] = {}
    for school in schools:
        sid = school["id"]
        nd = _norm_name(school["district_name"])
        ns = _match_name(school["name"])
        exact[(nd, ns)] = sid
        content_tokens = frozenset(t for t in ns.split() if t not in _STOP_WORDS)
        by_district.setdefault(nd, []).append((sid, ns, content_tokens))
    return exact, by_district


def _lookup_school_id(
    district_name: str,
    school_name: str,
    exact: dict,
    by_district: dict,
) -> str | None:
    nd = _norm_name(district_name)
    ns = _match_name(school_name)
    ns = _FORMER_NAMES.get((nd, ns), ns)
    sid = exact.get((nd, ns))
    if sid:
        return sid
    candidates = by_district.get(nd, [])
    if not candidates:
        return None
    tokens_q = frozenset(t for t in ns.split() if t not in _STOP_WORDS)
    best_score = 0.0
    best_sid = None
    for cand_sid, cand_ns, cand_tokens in candidates:
        denom = max(len(tokens_q), len(cand_tokens))
        if denom == 0:
            continue
        score = len(tokens_q & cand_tokens) / denom
        if score > best_score:
            best_score = score
            best_sid = cand_sid
    if best_score >= 0.80:
        return best_sid
    return None


def _expand_year(short: str) -> str:
    """Convert OSPI short year '2023-24' to NCES full year '2023-2024'."""
    parts = short.split("-")
    if len(parts) == 2 and len(parts[1]) == 2:
        start = int(parts[0])
        end_short = int(parts[1])
        # End year is always start+1; derive century from that
        end_full = (start + 1) // 100 * 100 + end_short
        return f"{parts[0]}-{end_full}"
    return short


def _norm_district(raw: str) -> str | None:
    """Return canonical district name if raw district is in target list, else None."""
    return TARGET_DISTRICT_NAME_MAP.get(raw) or (raw if raw in _TARGET_DISTRICTS else None)


def merge_metrics(records: list[dict], metrics: dict, fields: tuple[str, ...]) -> None:
    """Copy fetched values into the records, leaving the EL years OSPI broke as they are."""
    for record in records:
        match = metrics.get((record["school_id"], record["year"]), {})
        for field in fields:
            if field == "english_learner_share" and record["year"] in EL_SAVED_YEARS:
                record.setdefault(field, None)
            else:
                record[field] = match.get(field)


def load_overrides(project_root: Path) -> dict[tuple[str, str], str]:
    """Load manual school-name overrides from data/ospi_overrides.csv.

    Each row: ospi_district, ospi_school, nces_school_id
    Returns {(norm_district, norm_school): nces_school_id}.
    """
    path = project_root / "data" / "ospi_overrides.csv"
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as f:
        return {
            (_norm_name(row["ospi_district"]), _norm_name(row["ospi_school"])): row["nces_school_id"]
            for row in csv.DictReader(f)
        }


def fetch_ospi_metrics(
    schools: list[dict],
    project_root: Path | None = None,
) -> dict[tuple[str, str], dict[str, float | None]]:
    """Download and join OSPI assessment and graduation data.

    Returns a dict keyed by (nces_school_id, year_label) mapping to metric values.
    Pass project_root to load manual overrides from data/ospi_overrides.csv.
    """
    overrides = load_overrides(project_root) if project_root else {}
    exact, by_district = _build_name_index(schools)

    def _resolve_school_id(canonical: str, school_name: str) -> str | None:
        key = (_norm_name(canonical), _norm_name(school_name))
        return overrides.get(key) or _lookup_school_id(canonical, school_name, exact, by_district)

    # key: (school_id, year) -> {ela_proficiency_rate, math_proficiency_rate, four_year_grad_rate}
    result: dict[tuple[str, str], dict[str, float | None]] = {}
    unmatched: set[tuple[str, str]] = set()

    def _get_or_create(sid: str, year: str) -> dict[str, float | None]:
        key = (sid, year)
        if key not in result:
            result[key] = {}
        return result[key]

    for _label, url in ASSESSMENT_DATASETS:
        print(f"Fetching assessment data: {url}", file=sys.stderr)
        rows = _fetch_csv(url, _ASSESSMENT_WHERE)

        for row in rows:
            raw_district = row.get("districtname", "")
            canonical = _norm_district(raw_district)
            if not canonical:
                continue

            school_name = row.get("schoolname", "")
            sid = _resolve_school_id(canonical, school_name)
            if not sid:
                unmatched.add((canonical, school_name))
                continue

            year = _expand_year(row.get("schoolyear", ""))
            subject = row.get("testsubject", "")
            value = _proficiency_value(row)
            # share of students expected to test who did; published even when the score is withheld
            participation = _parse_pct_string(row.get("percent_participation"))

            entry = _get_or_create(sid, year)
            if subject == "ELA":
                _put(entry, "ela_proficiency_rate", value)
                _put(entry, "ela_participation_rate", participation)
            elif subject == "Math":
                _put(entry, "math_proficiency_rate", value)
                _put(entry, "math_participation_rate", participation)

    for _label, url in GRADUATION_DATASETS:
        print(f"Fetching graduation data: {url}", file=sys.stderr)
        rows = _fetch_csv(url, _GRADUATION_WHERE)

        for row in rows:
            raw_district = row.get("districtname", "")
            canonical = _norm_district(raw_district)
            if not canonical:
                continue

            school_name = row.get("schoolname", "")
            sid = _resolve_school_id(canonical, school_name)
            if not sid:
                unmatched.add((canonical, school_name))
                continue

            year = _expand_year(row.get("schoolyear", ""))
            raw_rate = row.get("graduationrate", "")
            rate = _parse_pct_string(raw_rate)

            entry = _get_or_create(sid, year)
            _put(entry, "four_year_grad_rate", rate)

    for _label, url in SGP_DATASETS:
        print(f"Fetching SGP data: {url}", file=sys.stderr)
        rows = _fetch_csv(url, _SGP_WHERE)

        for row in rows:
            raw_district = row.get("districtname", "")
            canonical = _norm_district(raw_district)
            if not canonical:
                continue

            school_name = row.get("schoolname", "")
            sid = _resolve_school_id(canonical, school_name)
            if not sid:
                unmatched.add((canonical, school_name))
                continue

            year = _expand_year(row.get("schoolyear", ""))
            subject = row.get("subject", "")
            sgp = _parse_sgp(row.get("mediansgp", ""), row.get("datreason", row.get("suppression", "")))

            entry = _get_or_create(sid, year)
            if subject == "English Language Arts":
                _put(entry, "ela_growth_percentile", sgp)
            elif subject == "Math":
                _put(entry, "math_growth_percentile", sgp)

    if unmatched:
        for district, school in sorted(unmatched):
            print(f"  UNMATCHED OSPI school: {district!r} / {school!r}", file=sys.stderr)

    return result


def fetch_new_metrics(
    schools: list[dict],
    project_root: Path | None = None,
) -> dict[tuple[str, str], dict[str, float | None]]:
    """Download chronic absenteeism, discipline, EL share, and language data.

    Returns {(school_id, year): {metric_key: value}}.
    Each metric is absent from the dict (not None) if its dataset list is empty.
    """
    overrides = load_overrides(project_root) if project_root else {}
    exact, by_district = _build_name_index(schools)

    def _resolve(canonical: str, school_name: str) -> str | None:
        key = (_norm_name(canonical), _norm_name(school_name))
        return overrides.get(key) or _lookup_school_id(canonical, school_name, exact, by_district)

    result: dict[tuple[str, str], dict[str, float | None]] = {}
    unmatched: set[tuple[str, str]] = set()

    def _entry(sid: str, year: str) -> dict:
        return result.setdefault((sid, year), {})

    # ── Chronic absenteeism (SQSS datasets) ─────────────────────────────────
    for _label, url in CHRONIC_ABSENTEEISM_DATASETS:
        print(f"Fetching chronic absenteeism data: {url}", file=sys.stderr)
        rows = _fetch_csv(url, _ABSENTEEISM_WHERE)
        _logged_cols = False
        for row in rows:
            if not _is_absenteeism_row(row):
                continue
            canonical = _norm_district(_row_district_name(row))
            if not canonical:
                continue
            sid = _resolve(canonical, _row_school_name(row))
            if not sid:
                unmatched.add((canonical, _row_school_name(row)))
                continue
            year = _expand_year(_row_school_year(row))
            value = _absenteeism_value(row)
            if value is None and not _logged_cols:
                print(f"  INFO: SQSS cols sample: {list(row.keys())[:12]}", file=sys.stderr)
                _logged_cols = True
            _put(_entry(sid, year), "chronic_absentee_rate", value)

    # ── Discipline (short-term out-of-school suspension) ─────────────────────
    # Note: datalabel is NOT in the SoQL WHERE (causes 400) — filter in Python.
    for _label, url in DISCIPLINE_DATASETS:
        print(f"Fetching discipline data: {url}", file=sys.stderr)
        rows = _fetch_csv(url, _DISCIPLINE_WHERE)
        if rows:
            print(f"  INFO: discipline cols ({len(rows[0])} total): {list(rows[0].keys())}", file=sys.stderr)
        matched_rows = 0
        for row in rows:
            if not _is_all_students_row(row):
                continue
            if not _is_suspension_row(row):
                continue
            matched_rows += 1
            canonical = _norm_district(_row_district_name(row))
            if not canonical:
                continue
            sid = _resolve(canonical, _row_school_name(row))
            if not sid:
                unmatched.add((canonical, _row_school_name(row)))
                continue
            year = _expand_year(_row_school_year(row))
            value = _suspension_value(row)
            _put(_entry(sid, year), "suspension_rate", value)
        print(f"  matched {matched_rows} suspension rows from {url}", file=sys.stderr)

    # ── English Learner share (Enrollment datasets, wide format) ─────────────
    # OSPI enrollment datasets are wide-format: one row per school/gradelevel with
    # multilingual_learners (formerly english_language_learners) and all_students as columns.
    # WHERE clause pre-filters to gradelevel='All Grades'.
    for _label, url in ENGLISH_LEARNER_DATASETS:
        print(f"Fetching English Learner data: {url}", file=sys.stderr)
        all_rows = _fetch_csv(url, _ENROLLMENT_WHERE)
        matched_el = 0
        for row in all_rows:
            canonical = _norm_district(_row_district_name(row))
            if not canonical:
                continue
            sid = _resolve(canonical, _row_school_name(row))
            if not sid:
                unmatched.add((canonical, _row_school_name(row)))
                continue
            year = _expand_year(_row_school_year(row))
            # OSPI renamed this column to multilingual_learners in December 2026.
            # Stop if neither is there: a missing column must not read as 0%.
            learners = row.get("multilingual_learners", row.get("english_language_learners"))
            if learners is None:
                raise ValueError(f"English learner column missing from {url}")
            try:
                el = int(float(learners or 0))
                total = int(float(row.get("all_students") or 0))
            except (ValueError, TypeError):
                continue
            if total > 0:
                _entry(sid, year)["english_learner_share"] = el / total
                matched_el += 1
        print(f"  matched {matched_el} EL rows from {url}", file=sys.stderr)

    if unmatched:
        for district, school in sorted(unmatched):
            print(f"  UNMATCHED new-metric school: {district!r} / {school!r}", file=sys.stderr)

    return result
