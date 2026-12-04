"""
ingest_ml_predictions.py
========================
BI-32: Idempotent ML Predictions Ingestion into StudentAnalytics_DW
Module: 01_DataWarehouse_SQL/ETL_SQL
Author: Monzer Hassan (SQL Server & DW Architect)

Usage:
    python 01_DataWarehouse_SQL/ETL_SQL/ingest_ml_predictions.py [--server localhost] [--dry-run]

Description:
    Streams 04_Machine_Learning/data/processed/ml_predictions_sql_ready.csv
    into stg.ML_Predictions via pyodbc fast_executemany and invokes the
    idempotent T-SQL MERGE into dbo.ML_Predictions (preserving PK_ML_Predictions
    with zero duplicates) followed by 1:1 reconciliation against FactEnrollment.
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
from decimal import Decimal
from pathlib import Path

try:
    import pyodbc
except ImportError:
    pyodbc = None


REPO_ROOT = Path(__file__).resolve().parents[2]
PREDICTIONS_CSV = REPO_ROOT / "04_Machine_Learning" / "data" / "processed" / "ml_predictions_sql_ready.csv"
INGEST_SQL_PATH = Path(__file__).resolve().parent / "06_Ingest_ML_Predictions.sql"
DEFAULT_SERVER = "localhost"
DEFAULT_DATABASE = "StudentAnalytics_DW"


def connect_sql(server: str, database: str):
    if pyodbc is None:
        raise RuntimeError("pyodbc is required. Install with: pip install pyodbc")
    for driver in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server"):
        try:
            conn_str = (
                f"DRIVER={{{driver}}};SERVER={server};DATABASE={database};"
                "Trusted_Connection=yes;TrustServerCertificate=yes;"
            )
            return pyodbc.connect(conn_str, timeout=15)
        except pyodbc.Error:
            continue
    raise RuntimeError(f"Could not connect to {server}\\{database} with available ODBC drivers.")


def split_go_batches(sql_text: str) -> list[str]:
    batches, current = [], []
    for line in sql_text.splitlines():
        if line.strip().upper() == "GO":
            batch = "\n".join(current).strip()
            if batch:
                batches.append(batch)
            current = []
        else:
            current.append(line)
    tail = "\n".join(current).strip()
    if tail:
        batches.append(tail)
    return batches


def read_predictions_csv(csv_path: Path) -> list[tuple]:
    rows = []
    seen_keys = set()
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for r in reader:
            key = (int(r["id_student"]), r["code_module"].strip(), r["code_presentation"].strip())
            if key in seen_keys:
                raise ValueError(f"Duplicate PK found in source CSV: {key}")
            seen_keys.add(key)
            prob = Decimal(r["risk_probability"])
            if prob < Decimal("0") or prob > Decimal("1"):
                raise ValueError(f"Out-of-bounds risk_probability {prob} for {key}")
            rows.append((
                key[0],
                key[1],
                key[2],
                int(r["cutoff_day"]),
                r["predicted_class"].strip(),
                prob,
                r["risk_tier"].strip(),
                int(r["requires_intervention"]),
                r["top_reasons"].strip() or None,
                r["model_version"].strip(),
                r["created_at"].strip(),
            ))
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest ML predictions CSV into StudentAnalytics_DW.")
    parser.add_argument("--server", default=DEFAULT_SERVER)
    parser.add_argument("--database", default=DEFAULT_DATABASE)
    parser.add_argument("--csv", type=Path, default=PREDICTIONS_CSV)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    t0 = time.perf_counter()
    if not args.csv.exists():
        print(f"[FAIL] Missing predictions CSV: {args.csv}")
        return 1

    rows = read_predictions_csv(args.csv)
    print(f"[OK] Validated {len(rows):,} unique prediction rows from {args.csv.name}")
    if args.dry_run:
        print("DRY RUN PASSED.")
        return 0

    sql_batches = split_go_batches(INGEST_SQL_PATH.read_text(encoding="utf-8"))
    conn = connect_sql(args.server, args.database)
    try:
        cur = conn.cursor()
        # Ensure stg.ML_Predictions & dbo.ML_Predictions schema exist (all DDL batches prior to MERGE)
        for batch in sql_batches[:-1]:
            cur.execute(batch)
        conn.commit()

        cur.execute("TRUNCATE TABLE stg.ML_Predictions;")
        cur.fast_executemany = True
        cur.executemany(
            """
            INSERT INTO stg.ML_Predictions (
                id_student, code_module, code_presentation, cutoff_day,
                predicted_class, risk_probability, risk_tier, requires_intervention,
                top_reasons, model_version, created_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """,
            rows,
        )
        conn.commit()
        print(f"[OK] Loaded {len(rows):,} rows into stg.ML_Predictions")

        # Execute idempotent MERGE batch
        cur.execute(sql_batches[-1])
        conn.commit()

        # Reconcile count, uniqueness, and 1:1 FactEnrollment alignment
        cur.execute("SELECT COUNT(*), COUNT(DISTINCT CONCAT(id_student, '|', code_module, '|', code_presentation)) FROM dbo.ML_Predictions;")
        total_cnt, distinct_cnt = cur.fetchone()
        cur.execute("""
            SELECT COUNT(*)
            FROM dbo.ML_Predictions mp
            LEFT JOIN dbo.DimStudent ds ON mp.id_student = ds.id_student
            LEFT JOIN dbo.DimCourse dc ON mp.code_module = dc.code_module AND mp.code_presentation = dc.code_presentation
            LEFT JOIN dbo.FactEnrollment fe ON ds.StudentKey = fe.StudentKey AND dc.CourseKey = fe.CourseKey
            WHERE fe.EnrollmentKey IS NULL;
        """)
        orphan_cnt = cur.fetchone()[0]
        print(f"[RECONCILE] dbo.ML_Predictions={total_cnt:,}, unique_keys={distinct_cnt:,}, orphans_vs_FactEnrollment={orphan_cnt}")
        if total_cnt != len(rows) or distinct_cnt != len(rows) or orphan_cnt != 0:
            print("[FAIL] Reconciliation mismatch!")
            return 1
    finally:
        conn.close()

    print(f"RESULT: PASSED ({time.perf_counter() - t0:.2f}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
