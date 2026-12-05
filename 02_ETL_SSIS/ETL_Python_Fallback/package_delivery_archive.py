"""
package_delivery_archive.py
===========================
BI-49: Generates 02_ETL_SSIS/Documentation/DEPLOYMENT_MANIFEST.md with full
64-char SHA-256 checksums using canonical LF bytes (matching Git blobs) and
packages a deterministic, evaluator-ready archive (02_ETL_SSIS/Deployment/02_ETL_SSIS.zip)
excluding .vs/, bin/, obj/, __pycache__, *.zip, and DEPLOYMENT_MANIFEST.md itself
so manifest file counts & uncompressed byte totals match the ZIP 100.00%.
"""

from __future__ import annotations

import hashlib
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
OUT_ZIP = BASE_DIR / "Deployment" / "02_ETL_SSIS.zip"
MANIFEST_PATH = BASE_DIR / "Documentation" / "DEPLOYMENT_MANIFEST.md"

EXCLUDED_DIRS = {".vs", "bin", "obj", "__pycache__", ".pytest_cache"}
EXCLUDED_EXTS = {".zip", ".user", ".suo"}
BINARY_EXTS = {".ispac", ".png", ".jpg", ".jpeg", ".pdf", ".xlsx", ".zip"}
FIXED_ZIP_DT = (2026, 12, 4, 0, 0, 0)


def canonical_bytes(path: Path) -> bytes:
    """Return raw bytes for binaries, or LF-normalized bytes matching Git blobs for text."""
    raw = path.read_bytes()
    if path.suffix.lower() in BINARY_EXTS:
        return raw
    return raw.replace(b"\r\n", b"\n")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def collect_deliverable_files() -> list[Path]:
    """Return sorted payload files archived inside 02_ETL_SSIS.zip (excludes manifest itself)."""
    files = []
    for p in sorted(BASE_DIR.rglob("*")):
        if not p.is_file():
            continue
        if p.resolve() == MANIFEST_PATH.resolve():
            continue
        rel_parts = p.relative_to(BASE_DIR).parts
        if any(part in EXCLUDED_DIRS for part in rel_parts):
            continue
        if p.suffix.lower() in EXCLUDED_EXTS:
            continue
        files.append(p)
    return files


def build_and_verify_zip(files: list[Path]) -> tuple[int, int, str]:
    """Build deterministic LF-normalized ZIP and run clean-room extraction verification."""
    OUT_ZIP.parent.mkdir(parents=True, exist_ok=True)
    if OUT_ZIP.exists():
        OUT_ZIP.unlink()

    total_uncompressed = 0
    with zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in files:
            data = canonical_bytes(p)
            total_uncompressed += len(data)
            arcname = (Path("02_ETL_SSIS") / p.relative_to(BASE_DIR)).as_posix()
            zinfo = zipfile.ZipInfo(filename=arcname, date_time=FIXED_ZIP_DT)
            zinfo.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(zinfo, data)

    with tempfile.TemporaryDirectory() as tmpdir:
        with zipfile.ZipFile(OUT_ZIP, "r") as zf:
            zf.extractall(tmpdir)
            extracted_files = [p for p in Path(tmpdir).rglob("*") if p.is_file()]
            assert len(extracted_files) == len(files), (
                f"Zip count mismatch: extracted={len(extracted_files)} vs payload={len(files)}"
            )
            for req in (
                "02_ETL_SSIS/Deployment/StudentAnalytics_ETL.ispac",
                "02_ETL_SSIS/Packages/StudentSuccess_ETL.sln",
                "02_ETL_SSIS/Packages/StudentSuccess_ETL/Master_ETL_Orchestrator.dtsx",
                "02_ETL_SSIS/Documentation/README_ETL_Deployment.md",
                "02_ETL_SSIS/Documentation/ETL_Data_Reconciliation_Report.md",
                "02_ETL_SSIS/ETL_Python_Fallback/requirements.txt",
            ):
                assert (Path(tmpdir) / req).exists(), f"Missing from clean-room extract: {req}"

    zip_bytes = OUT_ZIP.read_bytes()
    return len(zip_bytes), total_uncompressed, sha256_bytes(zip_bytes)


def write_manifest(files: list[Path], zip_size: int, total_uncompressed: int, zip_sha256: str) -> None:
    """Write DEPLOYMENT_MANIFEST.md with full 64-char SHA-256 and exact LF byte totals."""
    lines = [
        "# 📦 BI-49: SSIS Delivery Archive & Deployment Manifest (`02_ETL_SSIS`)",
        "",
        "- **المسؤولة:** فيبرونيا عادل (Febronia Adel) — SSIS & ETL Pipeline Engineer",
        "- **المهمة:** `[Day 9] BI-49: SSIS Package Archiving & Deployment Manifest`",
        f"- **تاريخ الإصدار (UTC):** `{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}`",
        "- **البيئة المعتمدة:** Visual Studio 2022 + SQL Server 2022 (`StudentAnalytics_DW` / `MSOLEDBSQL.1`)",
        "- **ملف النشر الرسمي:** `02_ETL_SSIS/Deployment/StudentAnalytics_ETL.ispac`",
        "- **الأرشيف المضغوط النهائي:** `02_ETL_SSIS/Deployment/02_ETL_SSIS.zip`",
        f"- **بصمة الأرشيف المضغوط (`SHA-256`):** `{zip_sha256}` (`{zip_size:,}` bytes compressed)",
        "- **توحيد نهايات الأسطر:** جميع الملفات النصية داخل الأرشيف والمانيفست محسوبة بصيغة **`LF` (`\\n`)** المطابقة لمحتوى Git، بينما الملفات الثنائية (`.ispac`) محفوظة كما هي دون تعديل.",
        "",
        "---",
        "",
        "## 1. ملخص المكونات داخل الأرشيف (`02_ETL_SSIS.zip` Payload Inventory)",
        "",
        "| الملف (`02_ETL_SSIS/...`) | الحجم (`LF Bytes`) | البصمة الكاملة (`SHA-256`) |",
        "|---|---:|---|",
    ]

    computed_bytes = 0
    for p in files:
        rel = p.relative_to(BASE_DIR).as_posix()
        data = canonical_bytes(p)
        computed_bytes += len(data)
        digest = sha256_bytes(data)
        lines.append(f"| `{rel}` | `{len(data):,}` | `{digest}` |")

    assert computed_bytes == total_uncompressed
    lines.extend(
        [
            "",
            f"**إجمالي الملفات داخل الأرشيف (`02_ETL_SSIS.zip`):** `{len(files)}` ملفاً | **إجمالي الحجم غير المضغوط (`LF Bytes`):** `{total_uncompressed:,}` بايت (`02_ETL_SSIS/Documentation/DEPLOYMENT_MANIFEST.md` يُحفظ بجانب الأرشيف في المستودع ولا يدخل في عدّاد الحمولة).",
            "",
            "---",
            "",
            "## 2. متطلبات التشغيل المسبقة (`Pre-Requisites`)",
            "1. **قاعدة البيانات والـ Provider:** SQL Server 2022 + `Microsoft OLE DB Driver for SQL Server (MSOLEDBSQL.1)` + `SQL Server Integration Services (SSIS)` (أو SSDT في Visual Studio 2022).",
            "2. **متطلبات Python Fallback:** تنفيذ `pip install -r 02_ETL_SSIS/ETL_Python_Fallback/requirements.txt` (`pyodbc>=5.0.0`).",
            "3. **تنفيذ سكربتات التهيئة بالترتيب قبل تشغيل الحزم:**",
            "   - `01_DataWarehouse_SQL/DDL/01_create_database.sql` (مع مراعاة وجود مساحة قرص كافية لـ 10.65M صف في `StudentAnalytics_DW`).",
            "   - `02_ETL_SSIS/Staging/01_create_staging_tables.sql` و `02_create_dimension_staging_tables.sql`.",
            "   - `02_ETL_SSIS/Config/01_create_etl_log_table.sql` (جدول `dbo.ETL_Log` و `dbo.sp_LogETLEvent`).",
            "   - `01_DataWarehouse_SQL/DDL/02_create_dimensions.sql`, `03_create_facts.sql`, `04_create_ml_predictions.sql`.",
            "4. **متغيرات المشروع (`Project.params`):** ضبط `RawDataDirectory` و `SampleVleFilePath` (من العينة إلى `data/raw/studentVle.csv` الكامل) و `DW_ConnectionString`.",
            "5. **التسليم والربط:** اتبع خطوات [README_ETL_Deployment.md](README_ETL_Deployment.md) لنشر `Deployment/StudentAnalytics_ETL.ispac` عبر `ISDeploymentWizard.exe` إلى `SSISDB` وتشغيل `Master_ETL_Orchestrator.dtsx`.",
            "",
            "---",
            "",
            "## 3. تقارير الجودة والمطابقة المرفقة",
            "- تقرير إعادة التشغيل والتكامل (`BI-34` — على المستودع الرئيسي): [etl_rerun_test_report.md](https://github.com/mostafaelsonny/student-success-analytics/blob/develop/docs/etl_rerun_test_report.md)",
            "- تقرير المطابقة الإحصائية 100% (`BI-43`): [ETL_Data_Reconciliation_Report.md](ETL_Data_Reconciliation_Report.md)",
            "- قواعد القيم المفقودة والـ Idempotency (`BI-25`): [../Config/DerivedColumn_NullRules.md](../Config/DerivedColumn_NullRules.md)",
            "",
        ]
    )
    MANIFEST_PATH.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main() -> int:
    files = collect_deliverable_files()
    zip_size, total_uncompressed, zip_sha256 = build_and_verify_zip(files)
    write_manifest(files, zip_size, total_uncompressed, zip_sha256)
    print(f"[OK] Built deterministic LF archive -> {OUT_ZIP} ({len(files)} files, {total_uncompressed:,} uncompressed bytes, {zip_size:,} compressed bytes)")
    print(f"[OK] Wrote manifest -> {MANIFEST_PATH} (ZIP SHA-256: {zip_sha256})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
