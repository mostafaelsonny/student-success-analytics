"""
Zero-Leakage, Calibration, Subgroup Fairness & Confusion Matrix Audit (BI-46 - Day 8).
Component: 04_Machine_Learning/src/audit_model.py
"""

import json
import logging
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupKFold

from baseline_model import INTERVENTION_THRESHOLD
from feature_engineering import (
    DAY_28_CUTOFF,
    FORBIDDEN_LEAKAGE_COLUMNS,
    get_feature_columns,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ModelAudit")


def run_leakage_and_group_audit(matrix_df: pd.DataFrame, n_splits: int = 5) -> Dict:
    """Verifies Day 28 temporal cutoff and zero student-identity overlap across GroupKFold."""
    feature_cols = get_feature_columns(matrix_df)
    leaked_cols = sorted(set(feature_cols) & FORBIDDEN_LEAKAGE_COLUMNS)
    assert not leaked_cols, f"Forbidden leakage columns in X: {leaked_cols}"

    active_recency = matrix_df.loc[matrix_df["days_since_last_click"] < 99, "days_since_last_click"]
    min_days_since_last = float(active_recency.min()) if not active_recency.empty else 0.0
    assert min_days_since_last >= 0.0, (
        f"Temporal leakage detected: days_since_last_click={min_days_since_last} < 0 (date > {DAY_28_CUTOFF})"
    )

    gkf = GroupKFold(n_splits=n_splits)
    groups = matrix_df["id_student"]
    y = matrix_df["target_at_risk"].astype(int)
    max_overlap = 0
    for tr_idx, va_idx in gkf.split(matrix_df[feature_cols], y, groups=groups):
        overlap = len(set(groups.iloc[tr_idx]).intersection(set(groups.iloc[va_idx])))
        max_overlap = max(max_overlap, overlap)
        assert overlap == 0, f"Student identity leakage: {overlap} overlapping students!"

    return {
        "forbidden_columns_in_X": leaked_cols,
        "min_days_since_last_click": min_days_since_last,
        "max_implied_vle_day": DAY_28_CUTOFF - int(min_days_since_last),
        "groupkfold_splits": n_splits,
        "max_student_overlap": max_overlap,
        "leakage_audit_passed": True,
    }


def compute_subgroup_fairness(merged_df: pd.DataFrame, threshold: float = INTERVENTION_THRESHOLD) -> List[Dict]:
    """Audits AUC-ROC and Recall across gender, age_band, and disability subgroups."""
    records: List[Dict] = []
    for col in ["gender", "age_band", "disability"]:
        if col not in merged_df.columns:
            continue
        for val, grp in merged_df.groupby(col, dropna=False):
            y_g = grp["target_at_risk"].astype(int)
            p_g = grp["risk_probability"].astype(float)
            if y_g.nunique() < 2:
                continue
            pred_g = (p_g >= threshold).astype(int)
            records.append(
                {
                    "attribute": col,
                    "subgroup": str(val),
                    "count": int(len(grp)),
                    "at_risk_rate": round(float(y_g.mean()), 4),
                    "roc_auc": round(float(roc_auc_score(y_g, p_g)), 4),
                    "recall": round(float(recall_score(y_g, pred_g, zero_division=0)), 4),
                    "precision": round(float(precision_score(y_g, pred_g, zero_division=0)), 4),
                }
            )
    return records


def save_audit_figures(
    merged_df: pd.DataFrame,
    subgroup_records: List[Dict],
    figures_dir: Path,
) -> None:
    """Generates Calibration Curve and Subgroup Fairness charts."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")

    y = merged_df["target_at_risk"].astype(int)
    probs = merged_df["risk_probability"].astype(float)

    # 1. Calibration Curve + Probability Distribution
    prob_true, prob_pred = calibration_curve(y, probs, n_bins=10, strategy="uniform")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].plot(prob_pred, prob_true, marker="o", lw=2, color="#6c3483", label="LightGBM (OOF)")
    axes[0].plot([0, 1], [0, 1], "k--", lw=1, label="Perfectly Calibrated")
    axes[0].set_title(f"Calibration Curve (Brier = {brier_score_loss(y, probs):.4f})", fontweight="bold")
    axes[0].set_xlabel("Mean Predicted Probability")
    axes[0].set_ylabel("Observed At-Risk Fraction")
    axes[0].legend(loc="upper left")

    sns.histplot(probs, bins=25, color="#2980b9", edgecolor="white", ax=axes[1])
    axes[1].axvline(INTERVENTION_THRESHOLD, color="#c0392b", linestyle="--", lw=2, label="Intervention (0.40)")
    axes[1].axvline(0.70, color="#8e44ad", linestyle=":", lw=2, label="Critical (0.70)")
    axes[1].set_title("Predicted Risk Probability Distribution", fontweight="bold")
    axes[1].set_xlabel("risk_probability")
    axes[1].legend()

    plt.tight_layout()
    plt.savefig(figures_dir / "audit_calibration_curve.png", dpi=110)
    plt.close(fig)

    # 2. Subgroup Fairness Bar Chart
    sub_df = pd.DataFrame(subgroup_records)
    if not sub_df.empty:
        sub_df["label"] = sub_df["attribute"] + "=" + sub_df["subgroup"]
        melted = sub_df.melt(id_vars="label", value_vars=["roc_auc", "recall"], var_name="metric", value_name="score")
        fig, ax = plt.subplots(figsize=(10, 4.8))
        sns.barplot(data=melted, x="label", y="score", hue="metric", ax=ax, palette="Set2")
        ax.axhline(0.75, color="gray", linestyle="--", lw=1, label="AUC Target (0.75)")
        ax.axhline(0.70, color="red", linestyle=":", lw=1, label="Recall Target (0.70)")
        ax.set_ylim(0.5, 1.0)
        ax.set_title("Subgroup Fairness Audit (ROC-AUC & Recall@0.40)", fontweight="bold")
        ax.set_xlabel("")
        ax.tick_params(axis="x", rotation=20)
        ax.legend(loc="lower right")
        plt.tight_layout()
        plt.savefig(figures_dir / "audit_subgroup_fairness.png", dpi=110)
        plt.close(fig)


def generate_pdf_audit_report(audit_summary: Dict, figures_dir: Path, pdf_path: Path) -> None:
    """Creates a clean multi-page ML_Model_Audit_Report.pdf with metrics and audit plots."""
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    m = audit_summary["performance_at_0_40"]
    cm = audit_summary["confusion_matrix_0_40"]
    leak = audit_summary["leakage_audit"]
    fn_stats = audit_summary["false_negative_analysis"]

    with PdfPages(pdf_path) as pdf:
        # Page 1: Executive Summary & Audit Tables
        fig = plt.figure(figsize=(8.27, 11.69))
        fig.clf()
        ax = fig.add_axes([0.08, 0.05, 0.84, 0.90])
        ax.axis("off")

        lines = [
            ("ML Model Quality, Leakage & Confusion Matrix Audit Report", 16, "bold", "#4a235a"),
            ("Project: Student Success Analytics (OULAD Early Warning - Day 28) | Task: BI-46", 10, "normal", "#555555"),
            ("", 8, "normal", "black"),
            ("1. Zero-Leakage & Student Isolation Verification", 12, "bold", "#1b4f72"),
            (f"  - Forbidden leakage columns in X: {len(leak['forbidden_columns_in_X'])} (PASSED)", 10, "normal", "black"),
            (f"  - Max implied VLE interaction day: Day {leak['max_implied_vle_day']} <= 28 (PASSED)", 10, "normal", "black"),
            (f"  - GroupKFold splits: {leak['groupkfold_splits']} | Max student overlap: {leak['max_student_overlap']} (PASSED)", 10, "normal", "black"),
            ("", 8, "normal", "black"),
            ("2. Final Model Performance (OOF LightGBM @ Threshold 0.40)", 12, "bold", "#1b4f72"),
            (f"  - ROC-AUC:   {m['roc_auc']:.4f}  (Target > 0.75: PASSED)", 10, "normal", "black"),
            (f"  - PR-AUC:    {m['pr_auc']:.4f}", 10, "normal", "black"),
            (f"  - Recall:    {m['recall']:.4f}  (Target > 0.70: PASSED)", 10, "normal", "black"),
            (f"  - Precision: {m['precision']:.4f}  |  F1-Score: {m['f1']:.4f}  |  Brier Score: {m['brier_score']:.4f}", 10, "normal", "black"),
            ("", 8, "normal", "black"),
            ("3. Confusion Matrix & False Negative Error Analysis (n = 32,593)", 12, "bold", "#1b4f72"),
            (f"  - True Negatives (TN): {cm['tn']:,}  |  False Positives (FP): {cm['fp']:,}", 10, "normal", "black"),
            (f"  - False Negatives (FN): {cm['fn']:,} |  True Positives (TP): {cm['tp']:,}", 10, "normal", "black"),
            (f"  - FN Median Clicks (Day 28): {fn_stats['fn_median_clicks']:.1f} vs TP Median Clicks: {fn_stats['tp_median_clicks']:.1f}", 10, "normal", "black"),
            (f"  - FN Breakdown: Fail = {fn_stats['fn_fail_count']:,} | Withdrawn = {fn_stats['fn_withdrawn_count']:,}", 10, "normal", "black"),
            ("", 8, "normal", "black"),
            ("4. Subgroup Fairness Summary (ROC-AUC / Recall @ 0.40)", 12, "bold", "#1b4f72"),
        ]
        for sub in audit_summary["subgroup_fairness"]:
            lines.append((
                f"  - {sub['attribute']}={sub['subgroup']} (n={sub['count']:,}): AUC={sub['roc_auc']:.4f}, Recall={sub['recall']:.4f}",
                9.5,
                "normal",
                "black",
            ))

        y_pos = 0.96
        for text_str, size, weight, color in lines:
            ax.text(0.0, y_pos, text_str, fontsize=size, fontweight=weight, color=color, va="top", transform=ax.transAxes)
            y_pos -= 0.032 if size <= 10 else 0.042

        pdf.savefig(fig)
        plt.close(fig)

        # Page 2+: Embed Audit Figures
        for img_name in [
            "final_model_oof_roc_pr.png",
            "final_model_confusion_matrix.png",
            "audit_calibration_curve.png",
            "audit_subgroup_fairness.png",
        ]:
            img_path = figures_dir / img_name
            if img_path.exists():
                fig = plt.figure(figsize=(10, 6))
                img = plt.imread(img_path)
                plt.imshow(img)
                plt.axis("off")
                plt.tight_layout()
                pdf.savefig(fig)
                plt.close(fig)


def run_full_audit(ml_dir: Path) -> Dict:
    """Runs all Day 8 QA checks and generates JSON, Markdown, and PDF audit reports."""
    matrix_df = pd.read_csv(ml_dir / "data" / "processed" / "day28_feature_matrix.csv")
    preds_df = pd.read_csv(ml_dir / "data" / "processed" / "ml_predictions_sql_ready.csv")

    leakage_audit = run_leakage_and_group_audit(matrix_df, n_splits=5)

    merged = matrix_df.merge(
        preds_df[["id_student", "code_module", "code_presentation", "risk_probability", "predicted_class"]],
        on=["id_student", "code_module", "code_presentation"],
        how="inner",
    )
    assert len(merged) == len(matrix_df), "Audit merge row count mismatch!"

    y = merged["target_at_risk"].astype(int)
    probs = merged["risk_probability"].astype(float)
    preds = (probs >= INTERVENTION_THRESHOLD).astype(int)

    cm = confusion_matrix(y, preds)
    tn, fp, fn, tp = (int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1]))

    roc_auc = round(float(roc_auc_score(y, probs)), 4)
    recall = round(float(recall_score(y, preds)), 4)
    assert roc_auc > 0.75, f"ROC-AUC {roc_auc} below 0.75 threshold!"
    assert recall > 0.70, f"Recall {recall} below 0.70 threshold!"

    fn_rows = merged[(y == 1) & (preds == 0)]
    tp_rows = merged[(y == 1) & (preds == 1)]
    fn_analysis = {
        "fn_count": int(len(fn_rows)),
        "fn_median_clicks": round(float(fn_rows["total_clicks_day28"].median()), 2),
        "tp_median_clicks": round(float(tp_rows["total_clicks_day28"].median()), 2),
        "fn_fail_count": int((fn_rows["raw_final_result"] == "Fail").sum()),
        "fn_withdrawn_count": int((fn_rows["raw_final_result"] == "Withdrawn").sum()),
    }

    subgroup_records = compute_subgroup_fairness(merged, threshold=INTERVENTION_THRESHOLD)
    reports_dir = ml_dir / "reports"
    figures_dir = reports_dir / "figures"
    save_audit_figures(merged, subgroup_records, figures_dir)

    audit_summary = {
        "leakage_audit": leakage_audit,
        "performance_at_0_40": {
            "roc_auc": roc_auc,
            "pr_auc": round(float(average_precision_score(y, probs)), 4),
            "recall": recall,
            "precision": round(float(precision_score(y, preds)), 4),
            "f1": round(float(f1_score(y, preds)), 4),
            "brier_score": round(float(brier_score_loss(y, probs)), 4),
        },
        "confusion_matrix_0_40": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
        "false_negative_analysis": fn_analysis,
        "subgroup_fairness": subgroup_records,
    }

    with open(reports_dir / "ml_model_audit_metrics.json", "w", encoding="utf-8") as f:
        json.dump(audit_summary, f, indent=2)

    generate_pdf_audit_report(audit_summary, figures_dir, reports_dir / "ML_Model_Audit_Report.pdf")
    logger.info("Audit complete: AUC=%.4f, Recall@0.40=%.4f, FN=%d", roc_auc, recall, fn)
    return audit_summary


if __name__ == "__main__":
    ml_root = Path(__file__).resolve().parent.parent
    run_full_audit(ml_root)
