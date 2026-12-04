"""
verify_etl_artifacts.py
=======================
BI-37: Verifies production readiness and structural integrity of 02_ETL_SSIS:
  - Confirms all required config, SQL DDL, orchestrator, .ispac, and docs exist
  - Parses all XML files (.dtsx, .conmgr, .params, .dtproj) on disk
  - Checks StudentAnalytics_ETL.ispac is a valid non-empty archive under 50MB
  - Ensures no disallowed temporary build folders (.vs, bin, obj) exist
"""

import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

REQUIRED_PATHS = [
    BASE_DIR / "README.md",
    BASE_DIR / "Config" / "connections.template.json",
    BASE_DIR / "Config" / "01_create_etl_log_table.sql",
    BASE_DIR / "Config" / "DerivedColumn_NullRules.md",
    BASE_DIR / "Staging" / "01_create_staging_tables.sql",
    BASE_DIR / "Staging" / "02_create_dimension_staging_tables.sql",
    BASE_DIR / "Staging" / "03_truncate_staging_template.sql",
    BASE_DIR / "Packages" / "StudentSuccess_ETL.sln",
    BASE_DIR / "Packages" / "StudentSuccess_ETL" / "StudentSuccess_ETL.dtproj",
    BASE_DIR / "Packages" / "StudentSuccess_ETL" / "Master_ETL_Orchestrator.dtsx",
    BASE_DIR / "Deployment" / "StudentAnalytics_ETL.ispac",
    BASE_DIR / "Deployment" / "02_ETL_SSIS.zip",
    BASE_DIR / "Documentation" / "README_ETL_Deployment.md",
    BASE_DIR / "Documentation" / "ETL_Data_Reconciliation_Report.md",
    BASE_DIR / "Documentation" / "DEPLOYMENT_MANIFEST.md",
    BASE_DIR / "ETL_Python_Fallback" / "build_ispac.ps1",
    BASE_DIR / "ETL_Python_Fallback" / "null_rules_validator.py",
    BASE_DIR / "ETL_Python_Fallback" / "load_staging_py.py",
    BASE_DIR / "ETL_Python_Fallback" / "reconcile_source_to_dw.py",
    BASE_DIR / "ETL_Python_Fallback" / "package_delivery_archive.py",
]

DISALLOWED_DIRS = {".vs", "bin", "obj"}


def main() -> int:
    print("=" * 65)
    print("BI-37 — 02_ETL_SSIS Production Artifact & XML Integrity Check")
    print("=" * 65)
    ok = True

    for p in REQUIRED_PATHS:
        exists = p.exists()
        if not exists:
            ok = False
        print(f"[{'OK' if exists else 'FAIL'}] {p.relative_to(BASE_DIR)}")

    ispac_path = BASE_DIR / "Deployment" / "StudentAnalytics_ETL.ispac"
    if ispac_path.exists():
        size_bytes = ispac_path.stat().st_size
        with zipfile.ZipFile(ispac_path, "r") as zf:
            names = zf.namelist()
            dtsx_in_ispac = [n for n in names if n.lower().endswith(".dtsx")]
            conmgr_in_ispac = [n for n in names if n.lower().endswith(".conmgr")]
        ispac_ok = (0 < size_bytes < 50 * 1024 * 1024) and len(dtsx_in_ispac) >= 14 and len(conmgr_in_ispac) == 8
        if not ispac_ok:
            ok = False
        print(
            f"[{'OK' if ispac_ok else 'FAIL'}] StudentAnalytics_ETL.ispac: "
            f"{size_bytes:,} bytes, {len(dtsx_in_ispac)} packages, {len(conmgr_in_ispac)} conmgrs"
        )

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
        print(f"[FAIL] Temporary build folders found (remove before commit): {found_temp}")
        ok = False
    else:
        print("[OK] Clean directory — no .vs / bin / obj folders present.")

    print("RESULT:", "PASSED" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
