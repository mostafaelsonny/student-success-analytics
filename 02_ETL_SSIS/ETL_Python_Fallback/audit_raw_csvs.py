"""
audit_raw_csvs.py
=================
BI-02 / BI-08: Standalone CSV Deep Audit & SSIS Connection Config Verifier.
Runs completely locally without SQL Server.

Checks:
  1. Verifies all CSV files in data/raw/ and data/samples/sample_studentVle_10k.csv
  2. Counts exact rows, missing/empty/"?" markers per column, and max string lengths
  3. Validates 7 FF_*.conmgr XML files and Project.params exist and parse cleanly
  4. Writes a local JSON summary in 02_ETL_SSIS/Documentation/csv_audit_summary.json
"""

import csv
import json
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BASE_DIR.parent
DATA_DIR = REPO_ROOT / "data"
PACKAGES_DIR = BASE_DIR / "Packages" / "StudentSuccess_ETL"
OUT_JSON = BASE_DIR / "Documentation" / "csv_audit_summary.json"

EXPECTED_FILES = {
    "courses.csv": DATA_DIR / "raw" / "courses.csv",
    "assessments.csv": DATA_DIR / "raw" / "assessments.csv",
    "vle.csv": DATA_DIR / "raw" / "vle.csv",
    "studentInfo.csv": DATA_DIR / "raw" / "studentInfo.csv",
    "studentRegistration.csv": DATA_DIR / "raw" / "studentRegistration.csv",
    "studentAssessment.csv": DATA_DIR / "raw" / "studentAssessment.csv",
    "sample_studentVle_10k.csv": DATA_DIR / "samples" / "sample_studentVle_10k.csv",
}


def audit_csv(path: Path) -> dict:
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        headers = next(reader)
        row_count = 0
        q_markers = {h: 0 for h in headers}
        empty_markers = {h: 0 for h in headers}
        max_len = {h: 0 for h in headers}

        for row in reader:
            row_count += 1
            for h, val in zip(headers, row):
                s = val.strip()
                if s == "?":
                    q_markers[h] += 1
                elif s == "":
                    empty_markers[h] += 1
                if len(val) > max_len[h]:
                    max_len[h] = len(val)

    return {
        "path": str(path.relative_to(REPO_ROOT)).replace("\\", "/"),
        "rows": row_count,
        "columns": headers,
        "question_mark_counts": {k: v for k, v in q_markers.items() if v > 0},
        "empty_counts": {k: v for k, v in empty_markers.items() if v > 0},
        "max_lengths": max_len,
    }


def check_ssis_xml_files() -> dict:
    checked = {}
    targets = (
        list(PACKAGES_DIR.glob("*.conmgr"))
        + list(PACKAGES_DIR.glob("*.dtsx"))
        + [PACKAGES_DIR / "Project.params"]
    )
    for p in sorted(targets):
        if not p.exists():
            checked[p.name] = {"exists": False, "valid_xml": False}
            continue
        try:
            tree = ET.parse(p)
            root = tree.getroot()
            entry: dict = {"exists": True, "valid_xml": True}
            if p.suffix.lower() == ".dtsx":
                dtsids = []
                bad_precedence = []
                for elem in root.iter():
                    for k, v in elem.attrib.items():
                        if k == "DTSID" or k.endswith("}DTSID"):
                            dtsids.append(v)
                    creation_name = next(
                        (
                            v
                            for k, v in elem.attrib.items()
                            if k == "CreationName" or k.endswith("}CreationName")
                        ),
                        "",
                    )
                    if creation_name == "Microsoft.ExecutePackageTask":
                        for child in elem:
                            if child.tag.endswith("PrecedenceConstraints"):
                                bad_precedence.append(
                                    elem.attrib.get(
                                        "{www.microsoft.com/SqlServer/Dts}ObjectName",
                                        "ExecutePackageTask",
                                    )
                                )
                dups = sorted({d for d in dtsids if dtsids.count(d) > 1})
                entry["duplicate_dtsids"] = dups
                entry["nested_execute_package_precedence"] = bad_precedence
                if dups or bad_precedence:
                    entry["valid_xml"] = False
                    entry["error"] = (
                        f"duplicate_dtsids={dups}, "
                        f"nested_execute_package_precedence={bad_precedence}"
                    )
            checked[p.name] = entry
        except ET.ParseError as exc:
            checked[p.name] = {"exists": True, "valid_xml": False, "error": str(exc)}
    return checked


def main() -> int:
    print("=" * 65)
    print("BI-02 / BI-08 — Local CSV Deep Audit & SSIS Config Verification")
    print("=" * 65)

    all_ok = True
    csv_report = {}

    for name, path in EXPECTED_FILES.items():
        if not path.exists():
            print(f"[FAIL] Missing CSV: {path}")
            csv_report[name] = {"exists": False}
            all_ok = False
            continue
        stats = audit_csv(path)
        csv_report[name] = {"exists": True, **stats}
        print(
            f"[OK] {name:<26} rows={stats['rows']:>8,}  "
            f"'?'={stats['question_mark_counts'] or 'none'}"
        )

    full_vle = DATA_DIR / "raw" / "studentVle.csv"
    print(
        f"\n[INFO] Full studentVle.csv (10.65M rows) present in data/raw/: "
        f"{'YES' if full_vle.exists() else 'NO (using sample_studentVle_10k.csv for dev)'}"
    )

    xml_report = check_ssis_xml_files()
    print("\n--- SSIS Connection Managers & Project.params XML Check ---")
    for fname, res in xml_report.items():
        ok = res.get("exists") and res.get("valid_xml")
        if not ok:
            all_ok = False
        print(f"[{'OK' if ok else 'FAIL'}] {fname}")

    summary = {
        "csv_audit": csv_report,
        "full_studentVle_present": full_vle.exists(),
        "ssis_config_xml_check": xml_report,
        "all_passed": all_ok,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"\nAudit report saved -> {OUT_JSON}")
    print("RESULT:", "PASSED" if all_ok else "FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
