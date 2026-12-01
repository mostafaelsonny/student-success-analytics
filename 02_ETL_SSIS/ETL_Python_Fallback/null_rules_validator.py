"""
null_rules_validator.py
=======================
BI-25: Standalone validator for SSIS Derived Column null-handling and
type-casting rules against the real OULAD CSV files (without SQL Server).

Validates:
  - All "?" values cast cleanly to None (NULL) or configured defaults
  - All numeric columns (id_student, id_assessment, weight, dates, clicks)
    parse without exceptions
  - Reproduces exact row counts expected in Staging and Idempotency checks
"""

import csv
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR.parent / "data"


def parse_nullable_int(val: str):
    s = val.strip()
    if s in ("?", ""):
        return None
    return int(s)


def parse_nullable_float(val: str, default=None):
    s = val.strip()
    if s in ("?", ""):
        return default
    return float(s)


def validate_courses() -> int:
    path = DATA_DIR / "raw" / "courses.csv"
    count = 0
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            int(row["module_presentation_length"])
            year = int(row["code_presentation"][:4])
            sess = row["code_presentation"][4:]
            assert year in (2013, 2014) and sess in ("B", "J")
            count += 1
    assert count == 22, f"Expected 22 courses, got {count}"
    return count


def validate_assessments() -> tuple[int, int]:
    path = DATA_DIR / "raw" / "assessments.csv"
    count, nulls = 0, 0
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            int(row["id_assessment"])
            float(row["weight"])
            d = parse_nullable_int(row["date"])
            if d is None:
                nulls += 1
            count += 1
    assert count == 206 and nulls == 11
    return count, nulls


def validate_vle() -> tuple[int, int]:
    path = DATA_DIR / "raw" / "vle.csv"
    count, nulls = 0, 0
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            int(row["id_site"])
            wf = parse_nullable_int(row["week_from"])
            wt = parse_nullable_int(row["week_to"])
            if wf is None or wt is None:
                nulls += 1
            count += 1
    assert count == 6364 and nulls == 5243
    return count, nulls


def validate_student_info() -> tuple[int, int]:
    path = DATA_DIR / "raw" / "studentInfo.csv"
    count, imd_unknown = 0, 0
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            int(row["id_student"])
            int(row["num_of_prev_attempts"])
            int(row["studied_credits"])
            imd = row["imd_band"].strip()
            if imd in ("?", ""):
                imd_unknown += 1
            count += 1
    assert count == 32593 and imd_unknown == 1111
    return count, imd_unknown


def validate_student_registration() -> tuple[int, int, int]:
    path = DATA_DIR / "raw" / "studentRegistration.csv"
    count, reg_null, unreg_null = 0, 0, 0
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            int(row["id_student"])
            if parse_nullable_int(row["date_registration"]) is None:
                reg_null += 1
            if parse_nullable_int(row["date_unregistration"]) is None:
                unreg_null += 1
            count += 1
    assert count == 32593 and reg_null == 45 and unreg_null == 22521
    return count, reg_null, unreg_null


def validate_student_assessment() -> tuple[int, int]:
    path = DATA_DIR / "raw" / "studentAssessment.csv"
    count, score_null = 0, 0
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            int(row["id_assessment"])
            int(row["id_student"])
            int(row["date_submitted"])
            assert row["is_banked"].strip() in ("0", "1")
            if parse_nullable_float(row["score"], default=None) is None:
                score_null += 1
            count += 1
    assert count == 173912 and score_null == 173
    return count, score_null


def validate_sample_vle() -> int:
    path = DATA_DIR / "samples" / "sample_studentVle_10k.csv"
    count = 0
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            int(row["id_student"])
            int(row["id_site"])
            int(row["date"])
            int(row["sum_click"])
            count += 1
    assert count == 10000
    return count


def main() -> int:
    print("=" * 60)
    print("BI-25 — Null-Handling & Type-Casting Rules Validator")
    print("=" * 60)

    c = validate_courses()
    print(f"[PASS] courses.csv             rows={c:,}")

    a, an = validate_assessments()
    print(f"[PASS] assessments.csv         rows={a:,}  date_null={an}")

    v, vn = validate_vle()
    print(f"[PASS] vle.csv                 rows={v:,}  week_null={vn}")

    si, sn = validate_student_info()
    print(f"[PASS] studentInfo.csv         rows={si:,}  imd_unknown={sn}")

    sr, rn, un = validate_student_registration()
    print(f"[PASS] studentRegistration.csv rows={sr:,}  reg_null={rn}  unreg_null={un}")

    sa, scn = validate_student_assessment()
    print(f"[PASS] studentAssessment.csv   rows={sa:,}  score_null={scn} (confirmed BI-06 rule: '?' -> NULL)")

    sv = validate_sample_vle()
    print(f"[PASS] sample_studentVle_10k   rows={sv:,}")

    print("\nALL NULL & CASTING RULES PASSED WITHOUT ERRORS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
