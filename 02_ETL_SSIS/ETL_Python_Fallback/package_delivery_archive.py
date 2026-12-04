"""
package_delivery_archive.py
===========================
BI-49: Generates 02_ETL_SSIS/Documentation/DEPLOYMENT_MANIFEST.md with SHA-256
checksums and packages a clean, evaluator-ready delivery archive
(02_ETL_SSIS/Deployment/02_ETL_SSIS.zip) excluding .vs/, bin/, obj/, __pycache__, and *.zip.
Also performs a clean-room extraction test to confirm zero missing artifacts.
"""

from __future__ import annotations

import hashlib
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BASE_DIR.parent
OUT_ZIP = BASE_DIR / "Deployment" / "02_ETL_SSIS.zip"
MANIFEST_PATH = BASE_DIR / "Documentation" / "DEPLOYMENT_MANIFEST.md"

EXCLUDED_DIRS = {".vs", "bin", "obj", "__pycache__", ".pytest_cache"}
EXCLUDED_EXTS = {".zip", ".user", ".suo"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def collect_deliverable_files() -> list[Path]:
    files = []
    for p in sorted(BASE_DIR.rglob("*")):
        if not p.is_file():
            continue
        rel_parts = p.relative_to(BASE_DIR).parts
        if any(part in EXCLUDED_DIRS for part in rel_parts):
            continue
        if p.suffix.lower() in EXCLUDED_EXTS:
            continue
        files.append(p)
    return files


def write_manifest(files: list[Path]) -> None:
    lines = [
        "# 📦 BI-49: SSIS Delivery Archive & Deployment Manifest (`02_ETL_SSIS`)",
        "",
        "- **المسؤولة:** فيبرونيا عادل (Febronia Adel) — SSIS & ETL Pipeline Engineer",
        "- **المهمة:** `[Day 9] BI-49: SSIS Package Archiving & Deployment Manifest`",
        f"- **تاريخ الإصدار (UTC):** `{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}`",
        "- **البيئة المعتمدة:** Visual Studio 2022 + SQL Server 2022 (`StudentAnalytics_DW` / `MSOLEDBSQL.1`)",
        "- **ملف النشر الرسمي:** `02_ETL_SSIS/Deployment/StudentAnalytics_ETL.ispac`",
        "- **الأرشيف المضغوط النهائي:** `02_ETL_SSIS/Deployment/02_ETL_SSIS.zip`",
        "",
        "---",
        "",
        "## 1. ملخص المكونات المُسلّمة (`Deliverables Inventory`)",
        "",
        "| الملف (`02_ETL_SSIS/...`) | الحجم (`Bytes`) | البصمة الأمنية (`SHA-256`) |",
        "|---|---:|---|",
    ]
    total_bytes = 0
    for p in files:
        rel = p.relative_to(BASE_DIR).as_posix()
        sz = p.stat().st_size
        total_bytes += sz
        digest = sha256_file(p)
        lines.append(f"| `{rel}` | `{sz:,}` | `{digest[:16]}...` |")

    lines.extend(
        [
            "",
            f"**إجمالي الملفات الموثقة:** `{len(files)}` ملفاً | **إجمالي الحجم غير المضغوط:** `{total_bytes:,}` بايت.",
            "",
            "---",
            "",
            "## 2. متطلبات التشغيل المسبقة (`Pre-Requisites`)",
            "1. **قاعدة البيانات والـ Provider:** SQL Server 2022 + `Microsoft OLE DB Driver for SQL Server (MSOLEDBSQL.1)` و `SQL Server Integration Services (SSIS)` (أو SSDT في Visual Studio 2022).",
            "2. **تنفيذ سكربتات التهيئة بالترتيب قبل تشغيل الحزم:**",
            "   - `01_DataWarehouse_SQL/DDL/01_create_database.sql` (أو إنشاء `StudentAnalytics_DW` على قرص ذي مساحة كافية لـ 10.65M صف).",
            "   - `02_ETL_SSIS/Staging/01_create_staging_tables.sql` و `02_create_dimension_staging_tables.sql`.",
            "   - `02_ETL_SSIS/Config/01_create_etl_log_table.sql` (جدول `dbo.ETL_Log` و `dbo.sp_LogETLEvent`).",
            "   - `01_DataWarehouse_SQL/DDL/02_create_dimensions.sql`, `03_create_facts.sql`, `04_create_ml_predictions.sql`.",
            "3. **متغيرات المشروع (`Project.params`):** ضبط `RawDataDirectory` و `SampleVleFilePath` (من العينة إلى `studentVle.csv` الكامل في الإنتاج) و `DW_ConnectionString`.",
            "4. **التسليم والربط:** اتبع خطوات [README_ETL_Deployment.md](README_ETL_Deployment.md) لنشر `Deployment/StudentAnalytics_ETL.ispac` عبر `ISDeploymentWizard.exe` إلى `SSISDB` وتشغيل `Master_ETL_Orchestrator.dtsx`.",
            "",
            "---",
            "",
            "## 3. تقارير الجودة والمطابقة المرفقة",
            "- تقرير إعادة التشغيل والتكامل (`BI-34`): [../../docs/etl_rerun_test_report.md](../../docs/etl_rerun_test_report.md)",
            "- تقرير المطابقة الإحصائية 100% (`BI-43`): [ETL_Data_Reconciliation_Report.md](ETL_Data_Reconciliation_Report.md)",
            "- قواعد القيم المفقودة والـ Idempotency (`BI-25`): [../Config/DerivedColumn_NullRules.md](../Config/DerivedColumn_NullRules.md)",
            "",
        ]
    )
    MANIFEST_PATH.write_text("\n".join(lines), encoding="utf-8")


def build_and_verify_zip(files: list[Path]) -> int:
    OUT_ZIP.parent.mkdir(parents=True, exist_ok=True)
    if OUT_ZIP.exists():
        OUT_ZIP.unlink()

    with zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in files:
            arcname = Path("02_ETL_SSIS") / p.relative_to(BASE_DIR)
            zf.write(p, arcname.as_posix())

    # Clean-room extraction verification
    with tempfile.TemporaryDirectory() as tmpdir:
        with zipfile.ZipFile(OUT_ZIP, "r") as zf:
            zf.extractall(tmpdir)
            extracted_files = [p for p in Path(tmpdir).rglob("*") if p.is_file()]
            assert len(extracted_files) == len(files), (
                f"Zip count mismatch: extracted={len(extracted_files)} vs source={len(files)}"
            )
            for req in (
                "02_ETL_SSIS/Deployment/StudentAnalytics_ETL.ispac",
                "02_ETL_SSIS/Packages/StudentSuccess_ETL.sln",
                "02_ETL_SSIS/Packages/StudentSuccess_ETL/Master_ETL_Orchestrator.dtsx",
                "02_ETL_SSIS/Documentation/DEPLOYMENT_MANIFEST.md",
                "02_ETL_SSIS/Documentation/README_ETL_Deployment.md",
                "02_ETL_SSIS/Documentation/ETL_Data_Reconciliation_Report.md",
            ):
                assert (Path(tmpdir) / req).exists(), f"Missing from clean-room extract: {req}"

    return OUT_ZIP.stat().st_size


def main() -> int:
    files = collect_deliverable_files()
    write_manifest(files)
    # Re-collect so DEPLOYMENT_MANIFEST.md is included inside 02_ETL_SSIS.zip
    files = collect_deliverable_files()
    zip_size = build_and_verify_zip(files)
    print(f"[OK] Wrote manifest -> {MANIFEST_PATH} ({len(files)} files indexed)")
    print(f"[OK] Built & verified clean-room extraction -> {OUT_ZIP} ({zip_size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
