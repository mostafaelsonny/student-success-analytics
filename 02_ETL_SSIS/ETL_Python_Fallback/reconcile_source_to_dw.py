"""
reconcile_source_to_dw.py
=========================
BI-43: Strict End-to-End ETL Stress Testing & Statistical Reconciliation
between Raw OULAD CSVs, SQL Server [stg].*, Star Schema [dbo].*, and [dbo].[ML_Predictions].

Verifies:
  1. 100.00% exact row counts across CSV -> Staging -> Star Schema -> ML_Predictions
  2. Exact NULL & '?' preservation counts (never converting missing scores to 0)
  3. Total VLE click conservation (39,605,099 clicks, zero deduplication)
  4. Student withdrawal alignment (final_result='Withdrawn' vs date_unregistration IS NOT NULL)
  5. Zero orphan FK keys and zero grain duplicates across Fact tables
  6. Records pass/fail audit in dbo.ETL_Log (if dbo.sp_LogETLEvent exists)
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import pyodbc

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw"
OUT_JSON = REPO_ROOT / "02_ETL_SSIS" / "Documentation" / "bi43_reconciliation_metrics.json"


def connect_sql(server: str, database: str):
    installed = pyodbc.drivers()
    for driver in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server"):
        if driver in installed:
            return pyodbc.connect(
                f"DRIVER={{{driver}}};SERVER={server};DATABASE={database};"
                "Trusted_Connection=yes;TrustServerCertificate=yes;",
                autocommit=False,
            )
    raise RuntimeError(f"No supported SQL Server ODBC driver found in: {installed}")


def audit_csvs() -> dict:
    t0 = time.perf_counter()
    stats: dict = {}

    def count_simple(fname: str, q_cols: list[str]) -> dict:
        rows = 0
        q_counts = {c: 0 for c in q_cols}
        with open(RAW_DIR / fname, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                rows += 1
                for c in q_cols:
                    if r[c].strip() in ("?", ""):
                        q_counts[c] += 1
        return {"rows": rows, "missing_counts": q_counts}

    stats["courses"] = count_simple("courses.csv", [])
    stats["assessments"] = count_simple("assessments.csv", ["date"])
    stats["vle"] = count_simple("vle.csv", ["week_from", "week_to"])

    # studentInfo: rows, unique id_student, imd_band missing, Withdrawn count
    si_rows = 0
    si_imd_missing = 0
    unique_students: set[str] = set()
    outcome_counts: dict[str, int] = {}
    withdrawn_keys: set[tuple[str, str, str]] = set()
    with open(RAW_DIR / "studentInfo.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            si_rows += 1
            unique_students.add(r["id_student"].strip())
            if r["imd_band"].strip() in ("?", ""):
                si_imd_missing += 1
            res = r["final_result"].strip()
            outcome_counts[res] = outcome_counts.get(res, 0) + 1
            if res == "Withdrawn":
                withdrawn_keys.add(
                    (r["code_module"].strip(), r["code_presentation"].strip(), r["id_student"].strip())
                )
    stats["studentInfo"] = {
        "rows": si_rows,
        "unique_students": len(unique_students),
        "missing_counts": {"imd_band": si_imd_missing},
        "outcomes": outcome_counts,
    }

    # studentRegistration: missing dates + unreg alignment with Withdrawn
    sr_rows = 0
    sr_reg_missing = 0
    sr_unreg_missing = 0
    sr_unreg_present = 0
    unreg_present_keys: set[tuple[str, str, str]] = set()
    with open(RAW_DIR / "studentRegistration.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            sr_rows += 1
            if r["date_registration"].strip() in ("?", ""):
                sr_reg_missing += 1
            if r["date_unregistration"].strip() in ("?", ""):
                sr_unreg_missing += 1
            else:
                sr_unreg_present += 1
                unreg_present_keys.add(
                    (r["code_module"].strip(), r["code_presentation"].strip(), r["id_student"].strip())
                )
    stats["studentRegistration"] = {
        "rows": sr_rows,
        "missing_counts": {"date_registration": sr_reg_missing, "date_unregistration": sr_unreg_missing},
        "unreg_non_null": sr_unreg_present,
        "unreg_present_and_withdrawn": len(unreg_present_keys & withdrawn_keys),
        "withdrawn_without_unreg_date": len(withdrawn_keys - unreg_present_keys),
        "unreg_present_not_withdrawn": len(unreg_present_keys - withdrawn_keys),
    }

    stats["studentAssessment"] = count_simple("studentAssessment.csv", ["score"])

    # Streaming full 10.65M studentVle.csv count & sum_click
    vle_rows = 0
    vle_clicks = 0
    with open(RAW_DIR / "studentVle.csv", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        click_idx = header.index("sum_click")
        for row in reader:
            vle_rows += 1
            vle_clicks += int(row[click_idx])
    stats["studentVle"] = {"rows": vle_rows, "total_clicks": vle_clicks}
    stats["csv_scan_seconds"] = round(time.perf_counter() - t0, 2)
    return stats


def audit_sql(conn) -> dict:
    t0 = time.perf_counter()
    cur = conn.cursor()

    def scalar(q: str) -> int:
        cur.execute(q)
        val = cur.fetchone()[0]
        return 0 if val is None else int(val)

    sql_stats = {
        "staging": {
            "courses": scalar("SELECT COUNT(*) FROM stg.courses;"),
            "assessments": scalar("SELECT COUNT(*) FROM stg.assessments;"),
            "assessments_null_date": scalar("SELECT SUM(CASE WHEN [date] IS NULL THEN 1 ELSE 0 END) FROM stg.assessments;"),
            "vle": scalar("SELECT COUNT(*) FROM stg.vle;"),
            "vle_null_week_from": scalar("SELECT SUM(CASE WHEN week_from IS NULL THEN 1 ELSE 0 END) FROM stg.vle;"),
            "vle_null_week_to": scalar("SELECT SUM(CASE WHEN week_to IS NULL THEN 1 ELSE 0 END) FROM stg.vle;"),
            "studentInfo": scalar("SELECT COUNT(*) FROM stg.studentInfo;"),
            "studentInfo_null_imd": scalar("SELECT SUM(CASE WHEN imd_band IS NULL THEN 1 ELSE 0 END) FROM stg.studentInfo;"),
            "studentRegistration": scalar("SELECT COUNT(*) FROM stg.studentRegistration;"),
            "studentReg_null_reg": scalar("SELECT SUM(CASE WHEN date_registration IS NULL THEN 1 ELSE 0 END) FROM stg.studentRegistration;"),
            "studentReg_null_unreg": scalar("SELECT SUM(CASE WHEN date_unregistration IS NULL THEN 1 ELSE 0 END) FROM stg.studentRegistration;"),
            "studentAssessment": scalar("SELECT COUNT(*) FROM stg.studentAssessment;"),
            "studentAssessment_null_score": scalar("SELECT SUM(CASE WHEN score IS NULL THEN 1 ELSE 0 END) FROM stg.studentAssessment;"),
            "studentVle": scalar("SELECT COUNT_BIG(*) FROM stg.studentVle;"),
            "studentVle_clicks": scalar("SELECT SUM(CAST(sum_click AS BIGINT)) FROM stg.studentVle;"),
        },
        "dw": {
            "DimCourse": scalar("SELECT COUNT(*) FROM dbo.DimCourse;"),
            "DimAssessment": scalar("SELECT COUNT(*) FROM dbo.DimAssessment;"),
            "DimAssessment_null_due": scalar("SELECT SUM(CASE WHEN date_due IS NULL THEN 1 ELSE 0 END) FROM dbo.DimAssessment;"),
            "DimVleResource": scalar("SELECT COUNT(*) FROM dbo.DimVleResource;"),
            "DimStudent": scalar("SELECT COUNT(*) FROM dbo.DimStudent;"),
            "DimDate": scalar("SELECT COUNT(*) FROM dbo.DimDate;"),
            "FactEnrollment": scalar("SELECT COUNT(*) FROM dbo.FactEnrollment;"),
            "FactEnrollment_unique_students": scalar("SELECT COUNT(DISTINCT StudentKey) FROM dbo.FactEnrollment;"),
            "FactEnrollment_withdrawn": scalar("SELECT SUM(CAST(is_withdrawn AS INT)) FROM dbo.FactEnrollment;"),
            "FactEnrollment_unreg_non_null": scalar("SELECT SUM(CASE WHEN date_unregistration IS NOT NULL THEN 1 ELSE 0 END) FROM dbo.FactEnrollment;"),
            "FactEnrollment_unreg_and_withdrawn": scalar("SELECT SUM(CASE WHEN date_unregistration IS NOT NULL AND is_withdrawn = 1 THEN 1 ELSE 0 END) FROM dbo.FactEnrollment;"),
            "FactEnrollment_withdrawn_no_unreg_date": scalar("SELECT SUM(CASE WHEN date_unregistration IS NULL AND is_withdrawn = 1 THEN 1 ELSE 0 END) FROM dbo.FactEnrollment;"),
            "FactEnrollment_unreg_not_withdrawn": scalar("SELECT SUM(CASE WHEN date_unregistration IS NOT NULL AND is_withdrawn = 0 THEN 1 ELSE 0 END) FROM dbo.FactEnrollment;"),
            "FactStudentAssessment": scalar("SELECT COUNT(*) FROM dbo.FactStudentAssessment;"),
            "FactStudentAssessment_missing_score": scalar("SELECT SUM(CAST(is_missing_score AS INT)) FROM dbo.FactStudentAssessment;"),
            "FactStudentAssessment_null_score": scalar("SELECT SUM(CASE WHEN score IS NULL THEN 1 ELSE 0 END) FROM dbo.FactStudentAssessment;"),
            "FactStudentActivity": scalar("SELECT COUNT_BIG(*) FROM dbo.FactStudentActivity;"),
            "FactStudentActivity_clicks": scalar("SELECT SUM(CAST(sum_click AS BIGINT)) FROM dbo.FactStudentActivity;"),
            "ML_Predictions": scalar("SELECT COUNT(*) FROM dbo.ML_Predictions;"),
        },
        "integrity": {
            "orphan_enrollment_student": scalar("SELECT COUNT(*) FROM dbo.FactEnrollment f LEFT JOIN dbo.DimStudent d ON f.StudentKey = d.StudentKey WHERE d.StudentKey IS NULL;"),
            "orphan_enrollment_course": scalar("SELECT COUNT(*) FROM dbo.FactEnrollment f LEFT JOIN dbo.DimCourse d ON f.CourseKey = d.CourseKey WHERE d.CourseKey IS NULL;"),
            "orphan_assess_student": scalar("SELECT COUNT(*) FROM dbo.FactStudentAssessment f LEFT JOIN dbo.DimStudent d ON f.StudentKey = d.StudentKey WHERE d.StudentKey IS NULL;"),
            "orphan_assess_assessment": scalar("SELECT COUNT(*) FROM dbo.FactStudentAssessment f LEFT JOIN dbo.DimAssessment d ON f.AssessmentKey = d.AssessmentKey WHERE d.AssessmentKey IS NULL;"),
            "orphan_activity_student": scalar("SELECT COUNT_BIG(*) FROM dbo.FactStudentActivity f LEFT JOIN dbo.DimStudent d ON f.StudentKey = d.StudentKey WHERE d.StudentKey IS NULL;"),
            "orphan_activity_vle": scalar("SELECT COUNT_BIG(*) FROM dbo.FactStudentActivity f LEFT JOIN dbo.DimVleResource d ON f.VleResourceKey = d.VleResourceKey WHERE d.VleResourceKey IS NULL;"),
            "dup_fact_enrollment_grain": scalar("SELECT COUNT(*) FROM (SELECT StudentKey, CourseKey FROM dbo.FactEnrollment GROUP BY StudentKey, CourseKey HAVING COUNT(*) > 1) x;"),
            "dup_fact_assess_grain": scalar("SELECT COUNT(*) FROM (SELECT StudentKey, AssessmentKey FROM dbo.FactStudentAssessment GROUP BY StudentKey, AssessmentKey HAVING COUNT(*) > 1) x;"),
        },
    }
    sql_stats["sql_audit_seconds"] = round(time.perf_counter() - t0, 2)
    return sql_stats


def main() -> int:
    parser = argparse.ArgumentParser(description="BI-43 Strict CSV-to-Staging-to-DW Reconciliation")
    parser.add_argument("--server", default="localhost")
    parser.add_argument("--database", default="StudentAnalytics_DW")
    args = parser.parse_args()

    print("=" * 72)
    print("BI-43 — Strict End-to-End CSV -> Staging -> Star Schema Reconciliation")
    print("=" * 72)

    csv_stats = audit_csvs()
    conn = connect_sql(args.server, args.database)
    try:
        sql_stats = audit_sql(conn)
        stg = sql_stats["staging"]
        dw = sql_stats["dw"]
        integ = sql_stats["integrity"]

        checks = [
            ("courses -> stg.courses -> DimCourse", csv_stats["courses"]["rows"], stg["courses"], dw["DimCourse"]),
            ("assessments -> stg.assessments -> DimAssessment", csv_stats["assessments"]["rows"], stg["assessments"], dw["DimAssessment"]),
            ("vle -> stg.vle -> DimVleResource", csv_stats["vle"]["rows"], stg["vle"], dw["DimVleResource"]),
            ("studentInfo -> stg.studentInfo -> FactEnrollment", csv_stats["studentInfo"]["rows"], stg["studentInfo"], dw["FactEnrollment"]),
            ("unique students -> DimStudent", csv_stats["studentInfo"]["unique_students"], dw["FactEnrollment_unique_students"], dw["DimStudent"]),
            ("studentAssessment -> stg -> FactStudentAssessment", csv_stats["studentAssessment"]["rows"], stg["studentAssessment"], dw["FactStudentAssessment"]),
            ("studentVle rows -> stg -> FactStudentActivity", csv_stats["studentVle"]["rows"], stg["studentVle"], dw["FactStudentActivity"]),
            ("studentVle clicks -> stg -> FactStudentActivity", csv_stats["studentVle"]["total_clicks"], stg["studentVle_clicks"], dw["FactStudentActivity_clicks"]),
            ("assessments missing date NULL", csv_stats["assessments"]["missing_counts"]["date"], stg["assessments_null_date"], dw["DimAssessment_null_due"]),
            ("studentAssessment missing score NULL", csv_stats["studentAssessment"]["missing_counts"]["score"], stg["studentAssessment_null_score"], dw["FactStudentAssessment_null_score"]),
            ("withdrawn enrollments (final_result=Withdrawn)", csv_stats["studentInfo"]["outcomes"]["Withdrawn"], dw["FactEnrollment_withdrawn"], dw["FactEnrollment_withdrawn"]),
            ("unregistered (date_unregistration NOT NULL)", csv_stats["studentRegistration"]["unreg_non_null"], dw["FactEnrollment_unreg_non_null"], dw["FactEnrollment_unreg_non_null"]),
            ("unregistered & Withdrawn match", csv_stats["studentRegistration"]["unreg_present_and_withdrawn"], dw["FactEnrollment_unreg_and_withdrawn"], dw["FactEnrollment_unreg_and_withdrawn"]),
            ("Withdrawn without unreg date (BI-06 edge case)", csv_stats["studentRegistration"]["withdrawn_without_unreg_date"], dw["FactEnrollment_withdrawn_no_unreg_date"], dw["FactEnrollment_withdrawn_no_unreg_date"]),
        ]

        all_pass = True
        for label, c_val, s_val, d_val in checks:
            match = (c_val == s_val == d_val)
            if not match:
                all_pass = False
            print(f"[{'PASS' if match else 'FAIL'}] {label:<50} CSV={c_val:>10,}  STG={s_val:>10,}  DW={d_val:>10,}")

        orphan_total = sum(integ.values())
        if orphan_total != 0 or dw["ML_Predictions"] != 32593:
            all_pass = False
        print(f"[{'PASS' if orphan_total == 0 else 'FAIL'}] Integrity Orphans & Grain Duplicates Total        = {orphan_total}")
        print(f"[{'PASS' if dw['ML_Predictions'] == 32593 else 'FAIL'}] dbo.ML_Predictions Row Count                      = {dw['ML_Predictions']:,}")

        report = {
            "csv": csv_stats,
            "sql": sql_stats,
            "all_passed": all_pass,
        }
        OUT_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"\nSaved metrics -> {OUT_JSON}")

        cur = conn.cursor()
        cur.execute("SELECT OBJECT_ID('dbo.sp_LogETLEvent', 'P');")
        if cur.fetchone()[0] is not None:
            cur.execute(
                "EXEC dbo.sp_LogETLEvent @PackageName=N'reconcile_source_to_dw.py', @TaskName=N'BI-43_Reconciliation', "
                "@EventType=?, @RowsRead=?, @RowsInserted=?, @ErrorDescription=?;",
                (
                    "SUCCESS" if all_pass else "ERROR",
                    csv_stats["studentVle"]["rows"],
                    dw["FactStudentActivity"],
                    f"CSV={csv_stats['csv_scan_seconds']}s, SQL={sql_stats['sql_audit_seconds']}s, Orphans={orphan_total}",
                ),
            )
            conn.commit()

        print("RESULT:", "PASSED" if all_pass else "FAILED")
        return 0 if all_pass else 1
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
