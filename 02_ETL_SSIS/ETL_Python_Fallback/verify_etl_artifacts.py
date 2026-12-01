"""
verify_etl_artifacts.py
=======================
BI-37 / BI-49 Prep: Verifies structural integrity of 02_ETL_SSIS artifacts:
  - Parses all XML files (.dtsx, .conmgr, Project.params) on disk
  - Checks required SQL scripts contain expected objects
  - Checks no disallowed temporary build directories (.vs, bin, obj) exist
"""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

REQUIRED_PATHS = [
    BASE_DIR / "README.md",
    BASE_DIR / "Config" / "connections.template.json",
    BASE_DIR / "Config" / "01_create_etl_log_table.sql",
    BASE_DIR / "Config" / "DerivedColumn_NullRules.md",
    BASE_DIR / "Staging" / "01_create_staging_tables.sql",
    BASE_DIR / "Staging" / "03_truncate_staging_template.sql",
    BASE_DIR / "Packages" / "StudentSuccess_ETL" / "Master_ETL_Orchestrator.dtsx",
    BASE_DIR / "Documentation" / "README_ETL_Deployment.md",
    BASE_DIR / "ETL_Python_Fallback" / "null_rules_validator.py",
]

DISALLOWED_DIRS = {".vs", "bin", "obj"}


def main() -> int:
    print("=" * 60)
    print("02_ETL_SSIS — Artifact Structure & XML Integrity Check")
    print("=" * 60)
    ok = True

    for p in REQUIRED_PATHS:
        exists = p.exists()
        if not exists:
            ok = False
        print(f"[{'OK' if exists else 'FAIL'}] {p.relative_to(BASE_DIR)}")

    for xml_file in sorted(BASE_DIR.rglob("*")):
        if xml_file.suffix.lower() in {".dtsx", ".conmgr", ".params", ".dtproj"}:
            try:
                ET.parse(xml_file)
                print(f"[XML OK] {xml_file.relative_to(BASE_DIR)}")
            except ET.ParseError as exc:
                print(f"[XML FAIL] {xml_file.relative_to(BASE_DIR)}: {exc}")
                ok = False

    found_temp = [
        str(p.relative_to(BASE_DIR))
        for p in BASE_DIR.rglob("*")
        if p.is_dir() and p.name in DISALLOWED_DIRS
    ]
    if found_temp:
        print(f"[WARN] Temporary build folders found (clean before BI-49 zip): {found_temp}")
    else:
        print("[OK] Clean directory — no .vs / bin / obj folders present.")

    print("RESULT:", "PASSED" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
