"""Quick profile of the Synthea CSVs to size the Stage 4 cohort.

Preview only: the cohort, outcome and feature definitions of record live in sql/.
Usage: python scripts/profile_data.py [csv_dir]
"""

import csv
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

DATA = Path(sys.argv[1] if len(sys.argv) > 1 else "data/synthea/csv")
T2D = "44054006"
HBA1C = "4548-4"
BMI = "39156-5"
REFERENCE_DATE = date(2026, 12, 1)
ACUTE = {"emergency", "inpatient"}


def rows(name):
    with open(DATA / f"{name}.csv", newline="", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def d(value):
    return date.fromisoformat(value[:10])


def main():
    birth = {r["Id"]: d(r["BIRTHDATE"]) for r in rows("patients")}
    death = {r["Id"]: d(r["DEATHDATE"]) for r in rows("patients") if r["DEATHDATE"]}
    print(f"patients: {len(birth)} ({len(death)} deceased)")

    diabetes_codes = Counter()
    first_dx = {}
    for r in rows("conditions"):
        if "diabet" in r["DESCRIPTION"].lower():
            diabetes_codes[(r["SYSTEM"], r["CODE"], r["DESCRIPTION"])] += 1
        if r["CODE"] == T2D:
            dx = d(r["START"])
            if r["PATIENT"] not in first_dx or dx < first_dx[r["PATIENT"]]:
                first_dx[r["PATIENT"]] = dx
    print("\ndiabetes-related condition codes:")
    for (system, code, desc), n in diabetes_codes.most_common():
        print(f"  {n:>6}  {system} {code}  {desc}")
    print(f"\npatients with T2D ({T2D}): {len(first_dx)}")
    by_year = Counter(x.year for x in first_dx.values())
    print("first T2D diagnosis by year:", dict(sorted(by_year.items())))

    classes = Counter()
    acute = defaultdict(list)
    first_seen = {}
    min_enc = None
    for r in rows("encounters"):
        cls = r["ENCOUNTERCLASS"]
        classes[cls] += 1
        start = d(r["START"])
        min_enc = start if min_enc is None or start < min_enc else min_enc
        p = r["PATIENT"]
        if p not in first_seen or start < first_seen[p]:
            first_seen[p] = start
        if cls in ACUTE and p in first_dx:
            acute[p].append(start)
    print(f"\nencounters from {min_enc} to {REFERENCE_DATE}")
    print("encounter classes:", dict(classes.most_common()))

    # Preview of eligibility; the real rules live in sql/cohort/.
    funnel = Counter()
    positives = 0
    for p, dx in first_dx.items():
        funnel["t2d"] += 1
        if (dx - birth[p]).days < 18 * 365.25:
            continue
        funnel["adult at dx"] += 1
        if (dx - first_seen.get(p, dx)).days < 730:
            continue
        funnel["2y history before dx"] += 1
        end = min(REFERENCE_DATE, death.get(p, REFERENCE_DATE))
        if (end - dx).days < 365:
            continue
        funnel["365d follow-up"] += 1
        if any(dx < a <= dx + timedelta(days=365) for a in acute[p]):
            positives += 1
    print("\ncohort preview funnel:", dict(funnel))
    n = funnel["365d follow-up"]
    if n:
        rate = positives / n
        print(f"outcome preview: {positives}/{n} = {rate:.1%} had an ED/inpatient visit in 365d")

    obs = Counter()
    for r in rows("observations"):
        obs[(r["CODE"], r["DESCRIPTION"])] += 1
    print("\nHbA1c rows:", sum(n for (c, _), n in obs.items() if c == HBA1C))
    print("BMI rows:", sum(n for (c, _), n in obs.items() if c == BMI))
    print("top observation codes:")
    for (code, desc), n in obs.most_common(15):
        print(f"  {n:>8}  {code}  {desc}")


if __name__ == "__main__":
    main()
