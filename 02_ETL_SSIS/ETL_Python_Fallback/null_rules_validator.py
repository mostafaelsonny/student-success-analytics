"""
null_rules_validator.py
=======================
BI-25: Validator for SSIS Derived Column missing-value rules, type casting,
and SSIS package idempotency checks across all 7 OULAD CSVs and *.dtsx files.

Validates:
  1. All "?" / "" values cast cleanly to None (SQL NULL — never 0 for score).
  2. All numeric/decimal columns parse with exact expected row & NULL counts.
  3. All Load_*.dtsx packages include SQL_Truncate_Staging + Derived Column rules.
  4. Master_ETL_Orchestrator.dtsx exists, is valid XML, and references all child packages.
"""

from __future__ import annotations

import csv
import sys
import xml.etree.ElementTree as ET
from decimal import Decimal
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR.parent / "data"
PKG_DIR = BASE_DIR / "Packages" / "StudentSuccess_ETL"


def parse_nullable_int(val: str) -> int | None:
    s = val.strip()
    return None if s in ("?", "") else int(s)


def parse_nullable_decimal(val: str) -> Decimal | None:
    s = val.strip()
    return None if s in ("?", "") else Decimal(s)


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
            Decimal(row["weight"])
            if parse_nullable_int(row["date"]) is None:
                nulls += 1
            count += 1
    assert count == 206 and nulls == 11, f"assessments mismatch: count={count}, nulls={nulls}"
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
            assert len(row["activity_type"].strip()) <= 50
            count += 1
    assert count == 6364 and nulls == 5243, f"vle mismatch: count={count}, nulls={nulls}"
    return count, nulls


def validate_student_info() -> tuple[int, int]:
    path = DATA_DIR / "raw" / "studentInfo.csv"
    count, imd_unknown = 0, 0
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            int(row["id_student"])
            int(row["num_of_prev_attempts"])
            int(row["studied_credits"])
            assert len(row["age_band"].strip()) <= 20
            assert len(row["final_result"].strip()) <= 30
            if row["imd_band"].strip() in ("?", ""):
                imd_unknown += 1
            count += 1
    assert count == 32593 and imd_unknown == 1111, f"studentInfo mismatch: {count}, {imd_unknown}"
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
            if parse_nullable_decimal(row["score"]) is None:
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


def validate_ssis_hardening() -> list[str]:
    expected_staging = [
        ("Load_Courses.dtsx", "[stg].[courses]", None),
        ("Load_Assessments.dtsx", "[stg].[assessments]", "NULL(DT_I4)"),
        ("Load_Vle.dtsx", "[stg].[vle]", "NULL(DT_I4)"),
        ("Load_StudentInfo.dtsx", "[stg].[studentInfo]", "NULL(DT_WSTR, 50)"),
        ("Load_StudentAssessment.dtsx", "[stg].[studentAssessment]", "NULL(DT_NUMERIC, 5, 2)"),
        ("Load_StudentRegistration.dtsx", "[stg].[studentRegistration]", "NULL(DT_I4)"),
        ("Load_StudentVle.dtsx", "[stg].[studentVle]", None),
    ]
    checked = []
    for pkg_name, table_ref, null_expr in expected_staging:
        pkg_path = PKG_DIR / pkg_name
        assert pkg_path.exists(), f"Missing SSIS package: {pkg_path}"
        xml_text = pkg_path.read_text(encoding="utf-8")
        ET.fromstring(xml_text)
        assert f"TRUNCATE TABLE {table_ref};" in xml_text, f"Missing TRUNCATE in {pkg_name}"
        if null_expr:
            assert null_expr in xml_text, f"Missing {null_expr} rule in {pkg_name}"
        checked.append(pkg_name)

    orch_path = PKG_DIR / "Master_ETL_Orchestrator.dtsx"
    assert orch_path.exists(), f"Missing orchestrator: {orch_path}"
    orch_text = orch_path.read_text(encoding="utf-8")
    ET.fromstring(orch_text)
    for child_pkg in [p for p, _, _ in expected_staging] + ["00_Master_Load_Dimensions.dtsx"]:
        assert f"<PackageName>{child_pkg}</PackageName>" in orch_text, (
            f"Master_ETL_Orchestrator missing child package reference: {child_pkg}"
        )
    checked.append("Master_ETL_Orchestrator.dtsx")
    return checked


def main() -> int:
    print("=" * 65)
    print("BI-25 — Null-Handling, Casting & SSIS Idempotency Validator")
    print("=" * 65)

    c = validate_courses()
    print(f"[PASS] courses.csv             rows={c:,}")

    a, an = validate_assessments()
    print(f"[PASS] assessments.csv         rows={a:,}  date_null={an}")

    v, vn = validate_vle()
    print(f"[PASS] vle.csv                 rows={v:,}  week_null={vn}")

    si, sn = validate_student_info()
    print(f"[PASS] studentInfo.csv         rows={si:,}  imd_band_null={sn}")

    sr, rn, un = validate_student_registration()
    print(f"[PASS] studentRegistration.csv rows={sr:,}  reg_null={rn}  unreg_null={un}")

    sa, scn = validate_student_assessment()
    print(f"[PASS] studentAssessment.csv   rows={sa:,}  score_null={scn} (BI-06 rule: '?' -> NULL)")

    sv = validate_sample_vle()
    print(f"[PASS] sample_studentVle_10k   rows={sv:,}")

    pkgs = validate_ssis_hardening()
    print(f"[PASS] SSIS Hardening Verified ({len(pkgs)} packages): {', '.join(pkgs)}")

    print("\nALL BI-25 NULL, CASTING & IDEMPOTENCY RULES PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
