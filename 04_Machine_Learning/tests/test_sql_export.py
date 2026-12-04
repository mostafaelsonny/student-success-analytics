"""
Tests for Inference, SHAP Top-3 Reasons & SQL Export Pipeline (BI-31).
Component: 04_Machine_Learning/tests/test_sql_export.py
"""

import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.pipeline import Pipeline
from sqlalchemy import create_engine

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from baseline_model import build_preprocessor  # noqa: E402
from export_predictions_to_sql import (  # noqa: E402
    detect_sqlserver_driver,
    export_dataframe_to_sql,
    load_features_from_sql,
    prepare_and_export,
)
from feature_engineering import get_feature_columns  # noqa: E402
from inference import build_sql_predictions_dataframe, score_student  # noqa: E402


def _make_sample_matrix(n: int = 30) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    y = (np.arange(n) % 2).astype(int)
    return pd.DataFrame(
        {
            "id_student": np.arange(5000, 5000 + n),
            "code_module": ["AAA"] * n,
            "code_presentation": ["2013J"] * n,
            "raw_final_result": np.where(y == 0, "Pass", "Fail"),
            "target_at_risk": y,
            "gender": rng.choice(["M", "F"], size=n),
            "highest_education_ord": rng.integers(0, 5, size=n),
            "age_band_ord": rng.integers(0, 3, size=n),
            "disability_flag": rng.integers(0, 2, size=n),
            "date_registration": rng.integers(-60, 0, size=n),
            "total_clicks_day28": y * 40 + rng.integers(0, 200, size=n),
            "active_days_day28": rng.integers(0, 25, size=n),
        }
    )


def test_build_sql_predictions_and_export_with_reconciliation(tmp_path):
    df = _make_sample_matrix(30)
    feature_cols = get_feature_columns(df)
    X = df[feature_cols]
    y = df["target_at_risk"]

    pipe = Pipeline(
        steps=[
            ("preprocessor", build_preprocessor(X)),
            ("classifier", LGBMClassifier(n_estimators=20, random_state=42, verbose=-1)),
        ]
    )
    pipe.fit(X, y)

    model_path = tmp_path / "final_risk_model.joblib"
    joblib.dump(pipe, model_path)

    probs = pipe.predict_proba(X)[:, 1]
    preds_df = pd.DataFrame(
        {
            "id_student": df["id_student"],
            "code_module": df["code_module"],
            "code_presentation": df["code_presentation"],
            "risk_probability": probs,
        }
    )

    sql_df = build_sql_predictions_dataframe(
        feature_matrix_df=df,
        predictions_df=preds_df,
        pipeline=pipe,
        shap_figure_path=tmp_path / "shap.png",
    )

    assert len(sql_df) == 30
    assert sql_df["risk_probability"].notnull().all()
    assert sql_df["risk_probability"].between(0.0, 1.0).all()
    assert set(sql_df["predicted_class"]).issubset({"At-Risk", "Successful"})
    assert sql_df["top_reasons"].notnull().all()
    assert (tmp_path / "shap.png").exists()

    engine = create_engine(f"sqlite:///{tmp_path / 'test_dw.db'}")
    db_count = export_dataframe_to_sql(sql_df, engine=engine, chunksize=10)
    assert db_count == 30

    # Also test single-student inference helper
    single = score_student(X.iloc[0].to_dict(), model_path=str(model_path))
    assert 0.0 <= single["risk_probability"] <= 1.0
    assert single["predicted_class"] in {"At-Risk", "Successful"}


def test_bidirectional_sql_pull_score_and_push_roundtrip(tmp_path):
    """
    Verifies full round-trip: pull Day 28 features from SQL (vw_ML_Features_Day28),
    score with early_warning_model.joblib + SHAP, and push back to ML_Predictions.
    """
    ml_dir = Path(__file__).resolve().parent.parent
    real_matrix = pd.read_csv(ml_dir / "data" / "processed" / "day28_feature_matrix.csv").head(25).copy()
    # Inject a forbidden column in SQL source to verify load_features_from_sql strips it
    real_matrix["date_unregistration"] = 45

    engine = create_engine(f"sqlite:///{tmp_path / 'roundtrip_dw.db'}")
    real_matrix.to_sql("vw_ML_Features_Day28", con=engine, index=False, if_exists="replace")

    pulled = load_features_from_sql(engine, view_name="dbo.vw_ML_Features_Day28")
    assert len(pulled) == 25
    assert "date_unregistration" not in pulled.columns

    # Prepare temporary ml_dir mirror pointing to the real saved model
    temp_ml = tmp_path / "ml_pkg"
    (temp_ml / "models").mkdir(parents=True)
    (temp_ml / "data" / "processed").mkdir(parents=True)
    (temp_ml / "reports" / "figures").mkdir(parents=True)
    model_bytes = (ml_dir / "models" / "early_warning_model.joblib").read_bytes()
    (temp_ml / "models" / "early_warning_model.joblib").write_bytes(model_bytes)

    exported_df = prepare_and_export(ml_dir=temp_ml, source="sql", dry_run=False, engine=engine)
    assert len(exported_df) == 25
    assert exported_df["risk_probability"].between(0.0, 1.0).all()
    assert exported_df["top_reasons"].notnull().all()

    written = pd.read_sql("SELECT * FROM ML_Predictions", con=engine)
    assert len(written) == 25
    assert isinstance(detect_sqlserver_driver(), str)
