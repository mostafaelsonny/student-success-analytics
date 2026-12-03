"""
load_staging_py.py
==================
BI-13 & BI-19: Python ETL Fallback / Verification Loader for OULAD Staging Tables.
Module: 02_ETL_SSIS/ETL_Python_Fallback
Author: Febronia Adel (SSIS & ETL Pipeline Engineer)

Usage:
    python load_staging_py.py [--server localhost] [--scope core|heavy|all] [--vle-sample] [--dry-run]

Description:
    Streams the 7 OULAD CSV files into SQL Server [stg].* tables with exact parity
    to the SSIS packages (Load_*.dtsx), including TRUNCATE TABLE idempotency,
    '?' -> SQL NULL conversion, batch streaming (50,000 rows), and SQL reconciliation.
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
import time
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable

try:
    import pyodbc
except ImportError:
    pyodbc = None


REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = REPO_ROOT / "data" / "raw"
SAMPLE_VLE_PATH = REPO_ROOT / "data" / "samples" / "sample_studentVle_10k.csv"
DEFAULT_SERVER = "localhost"
DEFAULT_DATABASE = "StudentAnalytics_DW"
DEFAULT_BATCH_SIZE = 50_000


def clean_str(val: str) -> str | None:
    s = val.strip()
    return None if s in ("", "?") else s


def clean_int(val: str) -> int | None:
    s = val.strip()
    return None if s in ("", "?") else int(s)


def clean_decimal(val: str) -> Decimal | None:
    s = val.strip()
    return None if s in ("", "?") else Decimal(s)


TABLE_SPECS: dict[str, dict[str, Any]] = {
    "courses": {
        "group": "core",
        "csv": "courses.csv",
        "table": "[stg].[courses]",
        "expected_rows": 22,
        "columns": ["code_module", "code_presentation", "module_presentation_length"],
        "parsers": [clean_str, clean_str, clean_int],
        "null_checks": [],
    },
    "assessments": {
        "group": "core",
        "csv": "assessments.csv",
        "table": "[stg].[assessments]",
        "expected_rows": 206,
        "columns": ["code_module", "code_presentation", "id_assessment", "assessment_type", "date", "weight"],
        "parsers": [clean_str, clean_str, clean_int, clean_str, clean_int, clean_decimal],
        "null_checks": [("date", 11)],
    },
    "vle": {
        "group": "core",
        "csv": "vle.csv",
        "table": "[stg].[vle]",
        "expected_rows": 6_364,
        "columns": ["id_site", "code_module", "code_presentation", "activity_type", "week_from", "week_to"],
        "parsers": [clean_int, clean_str, clean_str, clean_str, clean_int, clean_int],
        "null_checks": [("week_from", 5_243), ("week_to", 5_243)],
    },
    "studentInfo": {
        "group": "core",
        "csv": "studentInfo.csv",
        "table": "[stg].[studentInfo]",
        "expected_rows": 32_593,
        "columns": [
            "code_module", "code_presentation", "id_student", "gender", "region",
            "highest_education", "imd_band", "age_band", "num_of_prev_attempts",
            "studied_credits", "disability", "final_result",
        ],
        "parsers": [
            clean_str, clean_str, clean_int, clean_str, clean_str,
            clean_str, clean_str, clean_str, clean_int,
            clean_int, clean_str, clean_str,
        ],
        "null_checks": [("imd_band", 1_111)],
    },
    "studentAssessment": {
        "group": "core",
        "csv": "studentAssessment.csv",
        "table": "[stg].[studentAssessment]",
        "expected_rows": 173_912,
        "columns": ["id_assessment", "id_student", "date_submitted", "is_banked", "score"],
        "parsers": [clean_int, clean_int, clean_int, clean_int, clean_decimal],
        "null_checks": [("score", 173)],
    },
    "studentRegistration": {
        "group": "heavy",
        "csv": "studentRegistration.csv",
        "table": "[stg].[studentRegistration]",
        "expected_rows": 32_593,
        "columns": ["code_module", "code_presentation", "id_student", "date_registration", "date_unregistration"],
        "parsers": [clean_str, clean_str, clean_int, clean_int, clean_int],
        "null_checks": [("date_registration", 45), ("date_unregistration", 22_521)],
    },
    "studentVle": {
        "group": "heavy",
        "csv": "studentVle.csv",
        "table": "[stg].[studentVle]",
        "expected_rows": 10_655_280,
        "expected_sum_click": 39_605_099,
        "columns": ["code_module", "code_presentation", "id_student", "id_site", "date", "sum_click"],
        "parsers": [clean_str, clean_str, clean_int, clean_int, clean_int, clean_int],
        "null_checks": [],
    },
}


def connect_sql(server: str, database: str):
    if pyodbc is None:
        raise RuntimeError("pyodbc is not installed. Run: pip install pyodbc")
    installed = pyodbc.drivers()
    for driver in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server"):
        if driver in installed:
            conn_str = (
                f"DRIVER={{{driver}}};"
                f"SERVER={server};"
                f"DATABASE={database};"
                "Trusted_Connection=yes;"
                "TrustServerCertificate=yes;"
            )
            return pyodbc.connect(conn_str, autocommit=False)
    raise RuntimeError(f"No supported SQL Server ODBC driver found in: {installed}")


def resolve_csv_path(name: str, spec: dict[str, Any], vle_sample: bool) -> Path:
    if name == "studentVle" and vle_sample:
        return SAMPLE_VLE_PATH
    return RAW_DATA_DIR / spec["csv"]


def stream_csv_batches(
    csv_path: Path,
    columns: list[str],
    parsers: list[Callable[[str], Any]],
    batch_size: int,
):
    batch: list[tuple[Any, ...]] = []
    with open(csv_path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            parsed = tuple(fn(row[col]) for col, fn in zip(columns, parsers))
            batch.append(parsed)
            if len(batch) >= batch_size:
                yield batch
                batch = []
        if batch:
            yield batch


def load_table(
    conn,
    name: str,
    spec: dict[str, Any],
    csv_path: Path,
    batch_size: int,
    dry_run: bool,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    columns: list[str] = spec["columns"]
    parsers: list[Callable[[str], Any]] = spec["parsers"]

    if dry_run:
        count = 0
        for batch in stream_csv_batches(csv_path, columns, parsers, batch_size):
            count += len(batch)
        elapsed = time.perf_counter() - t0
        return {"rows_loaded": count, "elapsed_sec": elapsed, "sql_count": None}

    cur = conn.cursor()
    cur.execute(f"TRUNCATE TABLE {spec['table']};")
    conn.commit()

    col_list = ", ".join(f"[{c}]" for c in columns)
    placeholders = ", ".join("?" for _ in columns)
    insert_sql = f"INSERT INTO {spec['table']} WITH (TABLOCK) ({col_list}) VALUES ({placeholders});"
    cur.fast_executemany = True

    total = 0
    for batch in stream_csv_batches(csv_path, columns, parsers, batch_size):
        cur.executemany(insert_sql, batch)
        total += len(batch)
        if total % 1_000_000 == 0:
            conn.commit()
            print(f"    ... {name}: {total:,} rows committed ({time.perf_counter() - t0:.1f}s)")
    conn.commit()

    cur.execute(f"SELECT COUNT(*) FROM {spec['table']};")
    sql_count = cur.fetchone()[0]

    null_results = {}
    for col, _expected_null in spec["null_checks"]:
        cur.execute(f"SELECT SUM(CASE WHEN [{col}] IS NULL THEN 1 ELSE 0 END) FROM {spec['table']};")
        null_results[col] = int(cur.fetchone()[0] or 0)

    sum_click = None
    if name == "studentVle":
        cur.execute(f"SELECT SUM(CAST([sum_click] AS BIGINT)) FROM {spec['table']};")
        sum_click = int(cur.fetchone()[0] or 0)

    elapsed = time.perf_counter() - t0
    return {
        "rows_loaded": total,
        "sql_count": int(sql_count),
        "null_counts": null_results,
        "sum_click": sum_click,
        "elapsed_sec": elapsed,
    }


def log_etl_event(
    conn,
    execution_id: str,
    package_name: str,
    task_name: str,
    event_type: str,
    rows_read: int | None = None,
    rows_inserted: int | None = None,
    error_code: int | None = None,
    error_desc: str | None = None,
) -> None:
    if conn is None:
        return
    cur = conn.cursor()
    cur.execute("SELECT OBJECT_ID('dbo.sp_LogETLEvent', 'P');")
    if cur.fetchone()[0] is None:
        return
    cur.execute(
        "EXEC dbo.sp_LogETLEvent @ExecutionID=?, @PackageName=?, @TaskName=?, "
        "@EventType=?, @RowsRead=?, @RowsInserted=?, @ErrorCode=?, @ErrorDescription=?;",
        (execution_id, package_name, task_name, event_type, rows_read, rows_inserted, error_code, error_desc),
    )
    conn.commit()


def main() -> int:
    parser = argparse.ArgumentParser(description="Load OULAD CSVs into StudentAnalytics_DW [stg].* tables.")
    parser.add_argument("--server", default=DEFAULT_SERVER)
    parser.add_argument("--database", default=DEFAULT_DATABASE)
    parser.add_argument("--scope", choices=("core", "heavy", "all"), default="all")
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    parser.add_argument("--vle-sample", action="store_true", help="Use sample_studentVle_10k.csv instead of full CSV")
    parser.add_argument("--dry-run", action="store_true", help="Parse and validate transforms without touching SQL Server")
    args = parser.parse_args()

    selected = [
        (name, spec)
        for name, spec in TABLE_SPECS.items()
        if args.scope == "all" or spec["group"] == args.scope
    ]

    conn = None if args.dry_run else connect_sql(args.server, args.database)
    exec_id = f"py-{int(time.time())}"
    ok = True
    try:
        print("=" * 70)
        print(f"OULAD Staging Load (scope={args.scope}, dry_run={args.dry_run})")
        print("=" * 70)
        for name, spec in selected:
            pkg_name = f"Load_{name[0].upper()}{name[1:]}"
            csv_path = resolve_csv_path(name, spec, args.vle_sample)
            if not csv_path.exists():
                print(f"[FAIL] Missing CSV for {name}: {csv_path}")
                log_etl_event(conn, exec_id, pkg_name, "Check_CSV", "ERROR", error_code=-1, error_desc=f"Missing CSV: {csv_path}")
                ok = False
                continue

            log_etl_event(conn, exec_id, pkg_name, "DFT_Load", "START")
            res = load_table(conn, name, spec, csv_path, args.batch_size, args.dry_run)
            expected = 10_000 if (name == "studentVle" and args.vle_sample) else spec["expected_rows"]
            actual = res["rows_loaded"] if args.dry_run else res["sql_count"]
            match = actual == expected
            if not match:
                ok = False

            log_etl_event(
                conn,
                exec_id,
                pkg_name,
                "DFT_Load",
                "SUCCESS" if match else "ERROR",
                rows_read=res["rows_loaded"],
                rows_inserted=actual,
                error_code=None if match else -2,
                error_desc=f"Loaded in {res['elapsed_sec']:.2f}s" if match else f"Count mismatch: {actual} vs {expected}",
            )

            line = (
                f"[{'OK' if match else 'MISMATCH'}] {spec['table']:<26} "
                f"rows={actual:>10,} / expected={expected:>10,} ({res['elapsed_sec']:.2f}s)"
            )
            print(line)

            if not args.dry_run:
                for col, expected_null in spec["null_checks"]:
                    got_null = res["null_counts"][col]
                    null_ok = got_null == expected_null
                    if not null_ok:
                        ok = False
                    print(f"       NULL check [{col}]: {got_null:,} (expected {expected_null:,}) -> {'OK' if null_ok else 'FAIL'}")

                if name == "studentVle" and not args.vle_sample:
                    got_clicks = res["sum_click"]
                    exp_clicks = spec["expected_sum_click"]
                    clicks_ok = got_clicks == exp_clicks
                    if not clicks_ok:
                        ok = False
                    print(f"       SUM(sum_click): {got_clicks:,} (expected {exp_clicks:,}) -> {'OK' if clicks_ok else 'FAIL'}")
    finally:
        if conn is not None:
            conn.close()

    print("\nRESULT:", "PASSED" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
