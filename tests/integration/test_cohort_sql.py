"""End-to-end test of the cohort SQL on hand-built patients with known answers.

Builds an isolated copy of every table in Glue database acr_test, with data under the
test/ prefix of the data bucket, runs the real SQL files, checks each edge case, then
drops everything. The data end date is 2026-12-01, as in the production SQL.
"""

import csv
import gzip
import io

import boto3
import pytest

from acr.athena import run_query, stack_output
from acr.build import build_layer, clear_prefix, create_raw_tables

pytestmark = pytest.mark.integration

DB = "acr_test"
PREFIX = "test/"
INDEX = "2020-06-01"
T2D, CF_DIABETES, PREDIABETES, HBA1C = "44054006", "427089005", "714628002", "4548-4"

COLUMNS = {
    "patients": [
        "Id",
        "BIRTHDATE",
        "DEATHDATE",
        "SSN",
        "DRIVERS",
        "PASSPORT",
        "PREFIX",
        "FIRST",
        "MIDDLE",
        "LAST",
        "SUFFIX",
        "MAIDEN",
        "MARITAL",
        "RACE",
        "ETHNICITY",
        "GENDER",
        "BIRTHPLACE",
        "ADDRESS",
        "CITY",
        "STATE",
        "COUNTY",
        "FIPS",
        "ZIP",
        "LAT",
        "LON",
        "HEALTHCARE_EXPENSES",
        "HEALTHCARE_COVERAGE",
        "INCOME",
    ],
    "encounters": [
        "Id",
        "START",
        "STOP",
        "PATIENT",
        "ORGANIZATION",
        "PROVIDER",
        "PAYER",
        "ENCOUNTERCLASS",
        "CODE",
        "DESCRIPTION",
        "BASE_ENCOUNTER_COST",
        "TOTAL_CLAIM_COST",
        "PAYER_COVERAGE",
        "REASONCODE",
        "REASONDESCRIPTION",
    ],
    "conditions": ["START", "STOP", "PATIENT", "ENCOUNTER", "SYSTEM", "CODE", "DESCRIPTION"],
    "medications": [
        "START",
        "STOP",
        "PATIENT",
        "PAYER",
        "ENCOUNTER",
        "CODE",
        "DESCRIPTION",
        "BASE_COST",
        "PAYER_COVERAGE",
        "DISPENSES",
        "TOTALCOST",
        "REASONCODE",
        "REASONDESCRIPTION",
    ],
    "observations": [
        "DATE",
        "PATIENT",
        "ENCOUNTER",
        "CATEGORY",
        "CODE",
        "DESCRIPTION",
        "VALUE",
        "UNITS",
        "TYPE",
    ],
}

PATIENTS = [  # id, birth date, death date, sex
    ("p1_positive", "1970-01-01", "", "M"),
    ("p2_index_day_and_day366", "1970-01-01", "", "F"),
    ("p3_minor", "2005-01-01", "", "F"),
    ("p4_short_followup", "1970-01-01", "", "M"),
    ("p5_died_within_year", "1950-01-01", "2020-12-01", "M"),
    ("p6_cf_diabetes", "1970-01-01", "", "F"),
    ("p7_no_lookback", "1970-01-01", "", "M"),
    ("p8_day365_inpatient", "1970-01-01", "", "F"),
    ("p9_no_diabetes", "1970-01-01", "", "M"),
]
ENCOUNTERS = [  # patient, day, class
    *[(pid, "2010-01-01", "wellness") for pid, *_ in PATIENTS if pid != "p7_no_lookback"],
    ("p7_no_lookback", "2019-01-01", "wellness"),
    ("p1_positive", "2019-06-01", "emergency"),
    ("p1_positive", "2020-09-01", "emergency"),
    ("p2_index_day_and_day366", INDEX, "emergency"),
    ("p2_index_day_and_day366", "2021-06-02", "emergency"),
    ("p8_day365_inpatient", "2021-06-01", "inpatient"),
]
CONDITIONS = [  # patient, onset day, code
    *[
        (pid, INDEX, T2D)
        for pid in [
            "p1_positive",
            "p2_index_day_and_day366",
            "p3_minor",
            "p5_died_within_year",
            "p6_cf_diabetes",
            "p7_no_lookback",
            "p8_day365_inpatient",
        ]
    ],
    ("p4_short_followup", "2026-03-01", T2D),
    ("p6_cf_diabetes", "2015-01-01", CF_DIABETES),
    ("p1_positive", "2018-01-01", PREDIABETES),
]
OBSERVATIONS = [  # patient, day, code, value
    ("p1_positive", "2019-01-01", HBA1C, "6.1"),
    ("p1_positive", INDEX, HBA1C, "7.9"),
    ("p1_positive", "2020-06-02", HBA1C, "9.9"),
]


def ts(day: str) -> str:
    return f"{day}T10:00:00Z"


def fixture_rows() -> dict[str, list[dict]]:
    return {
        "patients": [
            {"Id": pid, "BIRTHDATE": birth, "DEATHDATE": death, "GENDER": sex}
            for pid, birth, death, sex in PATIENTS
        ],
        "encounters": [
            {
                "Id": f"e{i}",
                "START": ts(day),
                "STOP": ts(day),
                "PATIENT": pid,
                "ENCOUNTERCLASS": cls,
            }
            for i, (pid, day, cls) in enumerate(ENCOUNTERS)
        ],
        "conditions": [
            {"START": day, "PATIENT": pid, "SYSTEM": "SNOMED-CT", "CODE": code}
            for pid, day, code in CONDITIONS
        ],
        "medications": [],
        "observations": [
            {
                "DATE": ts(day),
                "PATIENT": pid,
                "CODE": code,
                "VALUE": value,
                "UNITS": "%",
                "TYPE": "numeric",
            }
            for pid, day, code, value in OBSERVATIONS
        ],
    }


def to_gz_csv(table: str, rows: list[dict]) -> bytes:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=COLUMNS[table], restval="", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return gzip.compress(buf.getvalue().encode("utf-8"))


def query(sql: str) -> dict[str, dict[str, str]]:
    """Rows keyed by their first column; NULL comes back as an empty string."""
    header, *rows = run_query(sql, database=DB).rows
    return {r[0]: dict(zip(header[1:], r[1:], strict=True)) for r in rows}


@pytest.fixture(scope="module")
def built():
    bucket = stack_output("DataBucketName")
    run_query(f"DROP DATABASE IF EXISTS {DB} CASCADE")
    clear_prefix(PREFIX)
    s3 = boto3.client("s3")
    for table, rows in fixture_rows().items():
        key = f"{PREFIX}raw/{table}/{table}.csv.gz"
        s3.put_object(Bucket=bucket, Key=key, Body=to_gz_csv(table, rows))
    run_query(f"CREATE DATABASE IF NOT EXISTS {DB}")
    create_raw_tables(database=DB, prefix=PREFIX)
    build_layer("curated", database=DB, prefix=PREFIX)
    build_layer("derived", database=DB, prefix=PREFIX)
    yield
    run_query(f"DROP DATABASE IF EXISTS {DB} CASCADE")
    clear_prefix(PREFIX)


def test_every_t2d_patient_is_a_candidate(built):
    got = query("SELECT patient_id FROM cohort_candidates")
    assert set(got) == {p[0] for p in PATIENTS} - {"p9_no_diabetes"}


def test_each_exclusion_rule_flags_its_patient(built):
    flags = query(
        "SELECT patient_id, cf_diabetes, adult_at_index, has_2y_lookback, has_365d_followup "
        "FROM cohort_candidates"
    )
    assert flags["p3_minor"]["adult_at_index"] == "false"
    assert flags["p4_short_followup"]["has_365d_followup"] == "false"
    assert flags["p5_died_within_year"]["has_365d_followup"] == "false"
    assert flags["p6_cf_diabetes"]["cf_diabetes"] == "true"
    assert flags["p7_no_lookback"]["has_2y_lookback"] == "false"


def test_cohort_keeps_only_fully_eligible_patients(built):
    expected = {"p1_positive", "p2_index_day_and_day366", "p8_day365_inpatient"}
    assert set(query("SELECT patient_id FROM cohort")) == expected


def test_outcome_window_is_day_1_to_day_365(built):
    out = query("SELECT patient_id, outcome_acute_365d FROM model_input")
    assert out["p1_positive"]["outcome_acute_365d"] == "1"
    assert out["p2_index_day_and_day366"]["outcome_acute_365d"] == "0"
    assert out["p8_day365_inpatient"]["outcome_acute_365d"] == "1"


def test_features_respect_prediction_time(built):
    f = query(
        "SELECT patient_id, prior_emergency_2y, prior_prediabetes, hba1c_latest FROM model_input"
    )
    assert f["p1_positive"]["prior_emergency_2y"] == "1"
    assert f["p1_positive"]["prior_prediabetes"] == "1"
    assert float(f["p1_positive"]["hba1c_latest"]) == pytest.approx(7.9)
    assert f["p2_index_day_and_day366"]["prior_emergency_2y"] == "0"
    assert f["p2_index_day_and_day366"]["hba1c_latest"] == ""
