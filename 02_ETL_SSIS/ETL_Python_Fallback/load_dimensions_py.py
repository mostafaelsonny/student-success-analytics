"""
load_dimensions_py.py
=====================
BI-08: Python ETL Fallback for loading Dimension tables
Module: 02_ETL_SSIS/ETL_Python_Fallback
Author: Febronia (SSIS & ETL Pipeline Engineer)

Usage:
    pip install pyodbc
    python load_dimensions_py.py [--server SERVERNAME] [--dry-run]

Description:
    Loads dimension tables into StudentAnalytics_DW using the
    Staging + T-SQL MERGE (Type 1 SCD) pattern — same logic as SSIS packages.
    Use this script when SSIS/dtexec is unavailable.
"""

import os
import csv
import argparse
import sys

try:
    import pyodbc
except ImportError:
    pyodbc = None

# ─── Configuration ────────────────────────────────────────────────────────────
RAW_DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "raw")
RAW_DATA_DIR = os.path.abspath(RAW_DATA_DIR)

DEFAULT_SERVER = "localhost"
DATABASE = "StudentAnalytics_DW"
DRIVER = "ODBC Driver 17 for SQL Server"

# ─── Merge SQL statements ─────────────────────────────────────────────────────
MERGE_DimCourse = """
MERGE dbo.DimCourse AS T
USING stg.DimCourse AS S
ON T.code_module = S.code_module AND T.code_presentation = S.code_presentation
WHEN MATCHED AND (
      ISNULL(T.module_presentation_length,-1) <> ISNULL(S.module_presentation_length,-1)
   OR ISNULL(T.presentation_year,-1)           <> ISNULL(S.presentation_year,-1)
   OR ISNULL(T.presentation_session,'')        <> ISNULL(S.presentation_session,'')
) THEN UPDATE SET
      T.module_presentation_length = S.module_presentation_length,
      T.presentation_year          = S.presentation_year,
      T.presentation_session       = S.presentation_session
WHEN NOT MATCHED BY TARGET THEN INSERT
  (code_module, code_presentation, module_presentation_length, presentation_year, presentation_session)
  VALUES
  (S.code_module, S.code_presentation, S.module_presentation_length, S.presentation_year, S.presentation_session);
"""

MERGE_DimAssessment = """
MERGE dbo.DimAssessment AS T
USING stg.DimAssessment AS S
ON T.id_assessment = S.id_assessment
WHEN MATCHED AND (
      ISNULL(T.code_module,'')        <> ISNULL(S.code_module,'')
   OR ISNULL(T.code_presentation,'') <> ISNULL(S.code_presentation,'')
   OR ISNULL(T.assessment_type,'')   <> ISNULL(S.assessment_type,'')
   OR ISNULL(T.date_due,-1)          <> ISNULL(S.date_due,-1)
   OR ISNULL(T.weight,-1)            <> ISNULL(S.weight,-1)
) THEN UPDATE SET
      T.code_module        = S.code_module,
      T.code_presentation  = S.code_presentation,
      T.assessment_type    = S.assessment_type,
      T.date_due           = S.date_due,
      T.weight             = S.weight
WHEN NOT MATCHED BY TARGET THEN INSERT
  (id_assessment, code_module, code_presentation, assessment_type, date_due, weight)
  VALUES
  (S.id_assessment, S.code_module, S.code_presentation, S.assessment_type, S.date_due, S.weight);
"""

MERGE_DimVleResource = """
MERGE dbo.DimVleResource AS T
USING stg.DimVleResource AS S
ON T.id_site = S.id_site
WHEN MATCHED AND (
      ISNULL(T.code_module,'')        <> ISNULL(S.code_module,'')
   OR ISNULL(T.code_presentation,'') <> ISNULL(S.code_presentation,'')
   OR ISNULL(T.activity_type,'')     <> ISNULL(S.activity_type,'')
   OR ISNULL(T.week_from,-1)         <> ISNULL(S.week_from,-1)
   OR ISNULL(T.week_to,-1)           <> ISNULL(S.week_to,-1)
) THEN UPDATE SET
      T.code_module       = S.code_module,
      T.code_presentation = S.code_presentation,
      T.activity_type     = S.activity_type,
      T.week_from         = S.week_from,
      T.week_to           = S.week_to
WHEN NOT MATCHED BY TARGET THEN INSERT
  (id_site, code_module, code_presentation, activity_type, week_from, week_to)
  VALUES
  (S.id_site, S.code_module, S.code_presentation, S.activity_type, S.week_from, S.week_to);
"""

MERGE_DimStudent = """
MERGE dbo.DimStudent AS T
USING stg.DimStudent AS S
ON T.id_student = S.id_student
WHEN MATCHED AND (
      ISNULL(T.gender,'')              <> ISNULL(S.gender,'')
   OR ISNULL(T.region,'')             <> ISNULL(S.region,'')
   OR ISNULL(T.highest_education,'')  <> ISNULL(S.highest_education,'')
   OR ISNULL(T.imd_band,'')           <> ISNULL(S.imd_band,'')
   OR ISNULL(T.age_band,'')           <> ISNULL(S.age_band,'')
   OR ISNULL(T.num_of_prev_attempts,-1) <> ISNULL(S.num_of_prev_attempts,-1)
   OR ISNULL(T.studied_credits,-1)    <> ISNULL(S.studied_credits,-1)
   OR ISNULL(T.disability,'')         <> ISNULL(S.disability,'')
) THEN UPDATE SET
      T.gender               = S.gender,
      T.region               = S.region,
      T.highest_education    = S.highest_education,
      T.imd_band             = S.imd_band,
      T.age_band             = S.age_band,
      T.num_of_prev_attempts = S.num_of_prev_attempts,
      T.studied_credits      = S.studied_credits,
      T.disability           = S.disability
WHEN NOT MATCHED BY TARGET THEN INSERT
  (id_student, gender, region, highest_education, imd_band, age_band,
   num_of_prev_attempts, studied_credits, disability)
  VALUES
  (S.id_student, S.gender, S.region, S.highest_education, S.imd_band, S.age_band,
   S.num_of_prev_attempts, S.studied_credits, S.disability);
"""


# ─── Helper functions ─────────────────────────────────────────────────────────

def null_or(val, cast_fn=None):
    """Return None if val is '?' or empty, else cast."""
    v = val.strip().strip('"')
    if v in ("?", "", "NULL", "null"):
        return None
    return cast_fn(v) if cast_fn else v


def load_dimension(cursor, conn, csv_path, stg_table, insert_sql, transform_fn, merge_sql, name):
    print(f"\n{'='*60}")
    print(f"  Loading {name}")
    print(f"  Source : {csv_path}")
    print(f"  Target : {stg_table}")
    print(f"{'='*60}")

    # 1. Truncate staging
    cursor.execute(f"TRUNCATE TABLE {stg_table}")
    conn.commit()

    # 2. Read CSV and transform
    rows = []
    with open(csv_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        seen = set()
        for raw in reader:
            row = transform_fn(raw)
            if row is not None:
                key = row[0]
                if stg_table == "stg.DimStudent":
                    # deduplicate on id_student (first occurrence wins)
                    if key in seen:
                        continue
                    seen.add(key)
                rows.append(row)

    # 3. Bulk insert into staging
    cursor.fast_executemany = True
    cursor.executemany(insert_sql, rows)
    conn.commit()
    print(f"  ✓ Inserted {len(rows):,} rows into {stg_table}")

    # 4. Run MERGE
    cursor.execute(merge_sql)
    conn.commit()
    print(f"  ✓ MERGE completed → dbo.{name}")


# ─── Transform functions ──────────────────────────────────────────────────────

def transform_course(r):
    code_pres = null_or(r["code_presentation"])
    yr   = int(code_pres[:4]) if code_pres and len(code_pres) >= 4 else None
    sess = code_pres[4:5]     if code_pres and len(code_pres) >= 5 else None
    length = null_or(r["module_presentation_length"], int)
    return (null_or(r["code_module"]),
            code_pres,
            length,
            yr,
            sess)

INSERT_DimCourse = """
INSERT INTO stg.DimCourse
  (code_module, code_presentation, module_presentation_length, presentation_year, presentation_session)
VALUES (?,?,?,?,?)
"""


def transform_assessment(r):
    return (
        null_or(r["id_assessment"], int),
        null_or(r["code_module"]),
        null_or(r["code_presentation"]),
        null_or(r["assessment_type"]),
        null_or(r["date"], int),
        null_or(r["weight"], float),
    )

INSERT_DimAssessment = """
INSERT INTO stg.DimAssessment
  (id_assessment, code_module, code_presentation, assessment_type, date_due, weight)
VALUES (?,?,?,?,?,?)
"""


def transform_vle(r):
    return (
        null_or(r["id_site"], int),
        null_or(r["code_module"]),
        null_or(r["code_presentation"]),
        null_or(r["activity_type"]),
        null_or(r["week_from"], int),
        null_or(r["week_to"], int),
    )

INSERT_DimVleResource = """
INSERT INTO stg.DimVleResource
  (id_site, code_module, code_presentation, activity_type, week_from, week_to)
VALUES (?,?,?,?,?,?)
"""


def transform_student(r):
    # Note (BI-06 grain alignment): num_of_prev_attempts (1,474 diffs), studied_credits (1,199 diffs),
    # and age_band (73 diffs) vary across enrollments for repeated id_student values.
    # Coordinate with Monzer to keep enrollment-varying attributes on FactEnrollment.
    return (
        null_or(r["id_student"], int),
        null_or(r["gender"]),
        null_or(r["region"]),
        null_or(r["highest_education"]),
        null_or(r["imd_band"]),
        null_or(r["age_band"]),
        null_or(r["num_of_prev_attempts"], int),
        null_or(r["studied_credits"], int),
        null_or(r["disability"]),
    )

INSERT_DimStudent = """
INSERT INTO stg.DimStudent
  (id_student, gender, region, highest_education, imd_band, age_band,
   num_of_prev_attempts, studied_credits, disability)
VALUES (?,?,?,?,?,?,?,?,?)
"""


# ─── Main ─────────────────────────────────────────────────────────────────────

def extract_and_transform(csv_path, stg_table, transform_fn):
    rows = []
    with open(csv_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        seen = set()
        for raw in reader:
            row = transform_fn(raw)
            if row is not None:
                key = row[0]
                if stg_table == "stg.DimStudent":
                    # deduplicate on id_student (first occurrence wins)
                    if key in seen:
                        continue
                    seen.add(key)
                rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description="Load dimension tables into StudentAnalytics_DW")
    parser.add_argument("--server", default=DEFAULT_SERVER, help="SQL Server instance name")
    parser.add_argument("--dry-run", action="store_true", help="Validate CSV transforms locally without SQL Server")
    args = parser.parse_args()

    tasks = [
        {
            "name": "DimCourse",
            "csv": os.path.join(RAW_DATA_DIR, "courses.csv"),
            "stg": "stg.DimCourse",
            "insert": INSERT_DimCourse,
            "transform": transform_course,
            "merge": MERGE_DimCourse,
        },
        {
            "name": "DimAssessment",
            "csv": os.path.join(RAW_DATA_DIR, "assessments.csv"),
            "stg": "stg.DimAssessment",
            "insert": INSERT_DimAssessment,
            "transform": transform_assessment,
            "merge": MERGE_DimAssessment,
        },
        {
            "name": "DimVleResource",
            "csv": os.path.join(RAW_DATA_DIR, "vle.csv"),
            "stg": "stg.DimVleResource",
            "insert": INSERT_DimVleResource,
            "transform": transform_vle,
            "merge": MERGE_DimVleResource,
        },
        {
            "name": "DimStudent",
            "csv": os.path.join(RAW_DATA_DIR, "studentInfo.csv"),
            "stg": "stg.DimStudent",
            "insert": INSERT_DimStudent,
            "transform": transform_student,
            "merge": MERGE_DimStudent,
        },
    ]

    if args.dry_run:
        print("=" * 60)
        print("  DRY-RUN — Validating CSV Transforms Locally")
        print("=" * 60)
        for t in tasks:
            rows = extract_and_transform(t["csv"], t["stg"], t["transform"])
            print(f"  [OK] {t['name']:<18} transformed rows = {len(rows):,}")
        print("\n✅ Dry-run validation passed!")
        return

    if pyodbc is None:
        print("ERROR: pyodbc not installed. Run: pip install pyodbc")
        sys.exit(1)

    conn_str = (
        f"Driver={{{DRIVER}}};"
        f"Server={args.server};"
        f"Database={DATABASE};"
        f"Trusted_Connection=Yes;"
    )

    print(f"Connecting to: {args.server}\\{DATABASE} ...")
    try:
        conn = pyodbc.connect(conn_str, autocommit=False, timeout=10)
    except pyodbc.Error as e:
        print(f"\nERROR: Cannot connect to SQL Server.")
        print(f"  Server   : {args.server}")
        print(f"  Database : {DATABASE}")
        print(f"  Detail   : {e}")
        print("\nTips:")
        print("  - Try --server .\\SQLEXPRESS  (for SQL Server Express)")
        print("  - Ensure SQL Server is running (services.msc)")
        print("  - Enable TCP/IP in SQL Server Configuration Manager")
        sys.exit(1)

    cursor = conn.cursor()
    print("Connected ✓\n")

    for t in tasks:
        load_dimension(
            cursor, conn,
            csv_path=t["csv"],
            stg_table=t["stg"],
            insert_sql=t["insert"],
            transform_fn=t["transform"],
            merge_sql=t["merge"],
            name=t["name"],
        )

    # ─── Verification ─────────────────────────────────────────────────────────
    print(f"\n{'='*60}")
    print("  VERIFICATION — Row Counts")
    print(f"{'='*60}")
    for tbl in ["dbo.DimCourse", "dbo.DimAssessment", "dbo.DimVleResource", "dbo.DimStudent"]:
        cursor.execute(f"SELECT COUNT(*) FROM {tbl}")
        cnt = cursor.fetchone()[0]
        print(f"  {tbl:<35} : {cnt:>8,} rows")

    cursor.close()
    conn.close()
    print("\n✅ All dimensions loaded successfully!")


if __name__ == "__main__":
    main()
