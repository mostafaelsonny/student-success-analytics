"""
verify_etl_artifacts.py
=======================
BI-37 / BI-49: Verifies production readiness and structural integrity of 02_ETL_SSIS:
  - Confirms all required config, SQL DDL, orchestrator, .ispac, .zip, and docs exist
  - Parses all XML files (.dtsx, .conmgr, .params, .dtproj) on disk
  - Checks StudentAnalytics_ETL.ispac is valid with 14 packages and 8 conmgrs (<50MB)
  - Verifies 02_ETL_SSIS.zip matches live canonical LF files bit-for-bit (catches stale ZIPs)
  - Verifies DEPLOYMENT_MANIFEST.md matches ZIP count, total LF bytes, ZIP SHA-256, and every file hash
  - Ensures no disallowed temporary build folders (.vs, bin, obj) exist
"""

from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from package_delivery_archive import (
    BASE_DIR,
    MANIFEST_PATH,
    OUT_ZIP,
    canonical_bytes,
    collect_deliverable_files,
    sha256_bytes,
)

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
    OUT_ZIP,
    BASE_DIR / "Documentation" / "README_ETL_Deployment.md",
    BASE_DIR / "Documentation" / "ETL_Data_Reconciliation_Report.md",
    MANIFEST_PATH,
    BASE_DIR / "ETL_Python_Fallback" / "requirements.txt",
    BASE_DIR / "ETL_Python_Fallback" / "build_ispac.ps1",
    BASE_DIR / "ETL_Python_Fallback" / "null_rules_validator.py",
    BASE_DIR / "ETL_Python_Fallback" / "load_staging_py.py",
    BASE_DIR / "ETL_Python_Fallback" / "reconcile_source_to_dw.py",
    BASE_DIR / "ETL_Python_Fallback" / "package_delivery_archive.py",
]

DISALLOWED_DIRS = {".vs", "bin", "obj"}


def verify_zip_and_manifest() -> bool:
    if not OUT_ZIP.exists() or not MANIFEST_PATH.exists():
        return False

    ok = True
    payload_files = collect_deliverable_files()
    expected_entries: dict[str, tuple[int, str]] = {}
    total_expected_bytes = 0

    for p in payload_files:
        data = canonical_bytes(p)
        total_expected_bytes += len(data)
        arcname = (Path("02_ETL_SSIS") / p.relative_to(BASE_DIR)).as_posix()
        expected_entries[arcname] = (len(data), sha256_bytes(data))

    actual_entries: dict[str, tuple[int, str]] = {}
    with zipfile.ZipFile(OUT_ZIP, "r") as zf:
        for name in zf.namelist():
            if name.endswith("/"):
                continue
            zdata = zf.read(name)
            actual_entries[name] = (len(zdata), sha256_bytes(zdata))

    missing_in_zip = set(expected_entries) - set(actual_entries)
    extra_in_zip = set(actual_entries) - set(expected_entries)
    stale_in_zip = [
        name for name in sorted(set(expected_entries) & set(actual_entries))
        if expected_entries[name] != actual_entries[name]
    ]

    if missing_in_zip or extra_in_zip or stale_in_zip:
        ok = False
        print(
            "[FAIL] 02_ETL_SSIS.zip is out of sync with disk! "
            f"missing={sorted(missing_in_zip)}, extra={sorted(extra_in_zip)}, stale={stale_in_zip}\n"
            "       Re-run: python 02_ETL_SSIS/ETL_Python_Fallback/package_delivery_archive.py"
        )
    else:
        print(
            f"[OK] 02_ETL_SSIS.zip matches live canonical LF files 100% "
            f"({len(actual_entries)} files, {total_expected_bytes:,} uncompressed bytes)"
        )

    manifest_text = MANIFEST_PATH.read_text(encoding="utf-8")
    zip_sha256 = sha256_bytes(OUT_ZIP.read_bytes())
    if zip_sha256 not in manifest_text:
        ok = False
        print(f"[FAIL] DEPLOYMENT_MANIFEST.md missing current ZIP SHA-256 ({zip_sha256})")
    if f"`{len(payload_files)}` ملفاً" not in manifest_text or f"`{total_expected_bytes:,}` بايت" not in manifest_text:
        ok = False
        print("[FAIL] DEPLOYMENT_MANIFEST.md summary count or total LF bytes does not match ZIP!")

    for p in payload_files:
        rel = p.relative_to(BASE_DIR).as_posix()
        arcname = f"02_ETL_SSIS/{rel}"
        sz, digest = expected_entries[arcname]
        expected_row = f"| `{rel}` | `{sz:,}` | `{digest}` |"
        if expected_row not in manifest_text:
            ok = False
            print(f"[FAIL] Manifest entry stale or missing for {rel}")

    if ok:
        print("[OK] DEPLOYMENT_MANIFEST.md matches all 64-char SHA-256 hashes, sizes, and ZIP totals.")
    return ok


def main() -> int:
    print("=" * 68)
    print("BI-37 / BI-49 — 02_ETL_SSIS Production Artifact & Integrity Check")
    print("=" * 68)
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

    if not verify_zip_and_manifest():
        ok = False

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
