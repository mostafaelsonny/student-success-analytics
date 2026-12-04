"""
Bidirectional SQL Server Integration for Day 28 Early Risk Predictions.
Supports:
  1. Reading features directly from SQL Server (dbo.vw_ML_Features_Day28 or DW tables)
     or from local processed CSVs (--source csv | sql).
  2. Scoring with early_warning_model.joblib + SHAP Top-3 reasons.
  3. Exporting validated predictions to dbo.ML_Predictions with fast_executemany
     and automatic row-count reconciliation.

Task ID: BI-31 (Day 6)
Component: 04_Machine_Learning/src/export_predictions_to_sql.py
"""

import argparse
import logging
import os
import urllib.parse
from pathlib import Path
from typing import Dict, Optional

import joblib
import numpy as np
import pandas as pd
import pyodbc
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from feature_engineering import (
    DAY_28_CUTOFF,
    FORBIDDEN_LEAKAGE_COLUMNS,
    extract_day28_features,
    get_feature_columns,
)
from inference import MODEL_VERSION, build_sql_predictions_dataframe

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ExportPredictionsToSQL")

SQL_CREATE_ML_PREDICTIONS = """
IF OBJECT_ID('dbo.ML_Predictions', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.ML_Predictions (
        id_student INT NOT NULL,
        code_module NVARCHAR(20) NOT NULL,
        code_presentation NVARCHAR(20) NOT NULL,
        cutoff_day INT NOT NULL,
        predicted_class NVARCHAR(20) NOT NULL,
        risk_probability DECIMAL(6, 4) NOT NULL,
        risk_tier NVARCHAR(30) NOT NULL,
        requires_intervention BIT NOT NULL,
        top_reasons NVARCHAR(300) NULL,
        model_version NVARCHAR(60) NOT NULL,
        created_at DATETIME2 NOT NULL,
        CONSTRAINT PK_ML_Predictions PRIMARY KEY (id_student, code_module, code_presentation)
    );
END
"""


def detect_sqlserver_driver() -> str:
    """Selects the best installed SQL Server ODBC driver on the host."""
    installed = pyodbc.drivers()
    preferred = [
        "ODBC Driver 18 for SQL Server",
        "ODBC Driver 17 for SQL Server",
        "SQL Server Native Client 11.0",
        "SQL Server",
    ]
    for drv in preferred:
        if drv in installed:
            return drv
    return os.getenv("SQL_SERVER_DRIVER", "ODBC Driver 17 for SQL Server")


def create_sqlserver_engine(
    server: Optional[str] = None,
    database: Optional[str] = None,
    driver: Optional[str] = None,
) -> Engine:
    """Creates a SQLAlchemy engine for SQL Server using pyodbc with fast_executemany."""
    srv = server or os.getenv("SQL_SERVER_HOST", "localhost")
    db = database or os.getenv("SQL_SERVER_DB", "StudentAnalytics_DW")
    drv = driver or os.getenv("SQL_SERVER_DRIVER") or detect_sqlserver_driver()
    user = os.getenv("SQL_SERVER_USER")
    password = os.getenv("SQL_SERVER_PASSWORD")

    if user and password:
        odbc_str = (
            f"DRIVER={{{drv}}};SERVER={srv};DATABASE={db};"
            f"UID={user};PWD={password};TrustServerCertificate=yes;"
        )
    else:
        odbc_str = (
            f"DRIVER={{{drv}}};SERVER={srv};DATABASE={db};"
            "Trusted_Connection=yes;TrustServerCertificate=yes;"
        )

    params = urllib.parse.quote_plus(odbc_str)
    return create_engine(f"mssql+pyodbc:///?odbc_connect={params}", fast_executemany=True)


def check_sql_connection(engine: Engine) -> Dict[str, object]:
    """Verifies database connectivity and checks presence of DW views/tables."""
    status: Dict[str, object] = {"connected": False, "objects": {}}
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
        status["connected"] = True
        if engine.dialect.name == "mssql":
            for obj in ("dbo.vw_ML_Features_Day28", "dbo.FactEnrollment", "dbo.ML_Predictions"):
                exists = conn.execute(
                    text("SELECT CASE WHEN OBJECT_ID(:name) IS NOT NULL THEN 1 ELSE 0 END"),
                    {"name": obj},
                ).scalar()
                status["objects"][obj] = bool(exists)
    return status


def load_features_from_sql(
    engine: Engine,
    view_name: str = "dbo.vw_ML_Features_Day28",
) -> pd.DataFrame:
    """
    Pulls Day 28 features from SQL Server.
    Uses dbo.vw_ML_Features_Day28 if present; otherwise falls back to querying
    the core DW tables (FactEnrollment, DimStudent, DimCourse, FactStudentActivity <= 28,
    FactStudentAssessment <= 28) and running extract_day28_features().
    """
    dialect = engine.dialect.name
    has_view = False

    with engine.connect() as conn:
        if dialect == "mssql":
            has_view = bool(
                conn.execute(
                    text("SELECT CASE WHEN OBJECT_ID(:v, 'V') IS NOT NULL THEN 1 ELSE 0 END"),
                    {"v": view_name},
                ).scalar()
            )
        else:
            # SQLite / generic SQL check
            tbl = view_name.split(".")[-1]
            rows = conn.execute(
                text("SELECT name FROM sqlite_master WHERE type IN ('table','view') AND name=:n"),
                {"n": tbl},
            ).fetchall()
            has_view = len(rows) > 0
            view_name = tbl

    if has_view:
        logger.info("Pulling Day 28 features from SQL object: %s", view_name)
        df = pd.read_sql(text(f"SELECT * FROM {view_name}"), con=engine)
        df = df.drop(columns=[c for c in FORBIDDEN_LEAKAGE_COLUMNS if c in df.columns], errors="ignore")
        return df

    logger.info("%s not found; extracting Day 28 features from DW Fact/Dim tables.", view_name)
    prefix = "dbo." if dialect == "mssql" else ""

    enroll_sql = f"""
        SELECT s.id_student, c.code_module, c.code_presentation,
               s.gender, s.region, s.highest_education, s.imd_band,
               fe.age_band, fe.num_of_prev_attempts, fe.studied_credits, s.disability,
               fe.date_registration, fe.final_result
        FROM {prefix}FactEnrollment fe
        JOIN {prefix}DimStudent s ON fe.StudentKey = s.StudentKey
        JOIN {prefix}DimCourse c ON fe.CourseKey = c.CourseKey
    """
    enroll_df = pd.read_sql(text(enroll_sql), con=engine)

    vle_sql = f"""
        SELECT s.id_student, c.code_module, c.code_presentation,
               v.id_site, v.activity_type, fa.date_relative AS date, fa.sum_click
        FROM {prefix}FactStudentActivity fa
        JOIN {prefix}DimStudent s ON fa.StudentKey = s.StudentKey
        JOIN {prefix}DimCourse c ON fa.CourseKey = c.CourseKey
        JOIN {prefix}DimVleResource v ON fa.VleResourceKey = v.VleResourceKey
        WHERE fa.date_relative <= :cutoff
    """
    vle_df = pd.read_sql(text(vle_sql), con=engine, params={"cutoff": DAY_28_CUTOFF})
    vle_meta = vle_df[["id_site", "activity_type"]].drop_duplicates("id_site")

    assess_sql = f"""
        SELECT a.id_assessment, a.code_module, a.code_presentation, a.date_due AS date
        FROM {prefix}DimAssessment a
        WHERE a.date_due <= :cutoff
    """
    assess_df = pd.read_sql(text(assess_sql), con=engine, params={"cutoff": DAY_28_CUTOFF})

    sa_sql = f"""
        SELECT a.id_assessment, s.id_student, fsa.date_submitted, fsa.score
        FROM {prefix}FactStudentAssessment fsa
        JOIN {prefix}DimStudent s ON fsa.StudentKey = s.StudentKey
        JOIN {prefix}DimAssessment a ON fsa.AssessmentKey = a.AssessmentKey
        WHERE fsa.date_submitted <= :cutoff
    """
    sa_df = pd.read_sql(text(sa_sql), con=engine, params={"cutoff": DAY_28_CUTOFF})

    student_info = enroll_df.drop(columns=["date_registration"])
    student_reg = enroll_df[["id_student", "code_module", "code_presentation", "date_registration"]]
    return extract_day28_features(
        student_info_df=student_info,
        student_reg_df=student_reg,
        student_vle_df=vle_df.drop(columns=["activity_type"]),
        vle_df=vle_meta,
        assessments_df=assess_df,
        student_assessment_df=sa_df,
        cutoff_day=DAY_28_CUTOFF,
    )


def export_dataframe_to_sql(
    sql_df: pd.DataFrame,
    engine: Engine,
    table_name: str = "ML_Predictions",
    schema: Optional[str] = "dbo",
    chunksize: int = 5000,
) -> int:
    """
    Writes ML_Predictions DataFrame to SQL Server using fast_executemany
    (avoiding SQL Server's 2,100-parameter RPC limit on method='multi')
    and reconciles the inserted row count.
    """
    assert sql_df["risk_probability"].notnull().all(), "NULL risk_probability cannot be exported!"
    assert sql_df["risk_probability"].between(0.0, 1.0).all(), "risk_probability out of bounds!"

    dialect = engine.dialect.name
    if dialect == "mssql":
        with engine.begin() as conn:
            conn.execute(text(SQL_CREATE_ML_PREDICTIONS))
            conn.execute(text(f"TRUNCATE TABLE {schema}.{table_name};"))
        # fast_executemany=True on mssql+pyodbc handles chunksize=5000 cleanly without 2100-param limit
        sql_df.to_sql(
            name=table_name,
            con=engine,
            schema=schema,
            if_exists="append",
            index=False,
            chunksize=chunksize,
        )
        qualified = f"{schema}.{table_name}"
    else:
        # SQLite / unit-test engines
        sql_df.to_sql(
            name=table_name,
            con=engine,
            if_exists="replace",
            index=False,
            method="multi",
            chunksize=min(chunksize, 50),
        )
        qualified = table_name

    with engine.connect() as conn:
        db_count = int(conn.execute(text(f"SELECT COUNT(*) FROM {qualified};")).scalar())

    assert db_count == len(sql_df), (
        f"Row count mismatch after export: DB={db_count} vs DataFrame={len(sql_df)}"
    )
    logger.info("Reconciled %s rows in %s.", f"{db_count:,}", qualified)
    return db_count


def score_feature_matrix_with_pipeline(
    feature_matrix: pd.DataFrame,
    pipeline,
) -> pd.DataFrame:
    """Scores a feature matrix with the saved sklearn Pipeline and builds predictions_df."""
    feature_cols = get_feature_columns(feature_matrix)
    X = feature_matrix[feature_cols].copy()
    probs = np.round(pipeline.predict_proba(X)[:, 1], 4)
    return pd.DataFrame(
        {
            "id_student": feature_matrix["id_student"].astype(int),
            "code_module": feature_matrix["code_module"].astype(str),
            "code_presentation": feature_matrix["code_presentation"].astype(str),
            "risk_probability": probs,
        }
    )


def prepare_and_export(
    ml_dir: Path,
    source: str = "csv",
    dry_run: bool = False,
    engine: Optional[Engine] = None,
) -> pd.DataFrame:
    """
    End-to-end pipeline:
      - source='csv': reads processed day28_feature_matrix.csv & OOF predictions_day28.csv
      - source='sql': pulls Day 28 features live from SQL Server, scores with saved model + SHAP
    Exports SQL-ready CSV and (unless dry_run=True) writes to dbo.ML_Predictions.
    """
    pipeline = joblib.load(ml_dir / "models" / "early_warning_model.joblib")
    db_engine = engine if engine is not None else (None if (dry_run and source == "csv") else create_sqlserver_engine())

    if source == "sql":
        assert db_engine is not None, "SQL engine required when source='sql'"
        feature_matrix = load_features_from_sql(db_engine)
        predictions_df = score_feature_matrix_with_pipeline(feature_matrix, pipeline)
    else:
        feature_matrix = pd.read_csv(ml_dir / "data" / "processed" / "day28_feature_matrix.csv")
        predictions_df = pd.read_csv(ml_dir / "data" / "processed" / "predictions_day28.csv")

    sql_df = build_sql_predictions_dataframe(
        feature_matrix_df=feature_matrix,
        predictions_df=predictions_df,
        pipeline=pipeline,
        model_version=MODEL_VERSION,
        shap_figure_path=ml_dir / "reports" / "figures" / "shap_feature_importance.png",
    )

    out_csv = ml_dir / "data" / "processed" / "ml_predictions_sql_ready.csv"
    sql_df.to_csv(out_csv, index=False)
    logger.info("Saved SQL-ready predictions (%d rows) to %s", len(sql_df), out_csv)

    if not dry_run:
        assert db_engine is not None
        export_dataframe_to_sql(sql_df, engine=db_engine)

    return sql_df


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bidirectional Day 28 ML <-> SQL Server Pipeline")
    parser.add_argument("--source", choices=["csv", "sql"], default="csv", help="Read features from CSV or SQL DW")
    parser.add_argument("--dry-run", action="store_true", help="Generate SQL-ready CSV & SHAP without DB write")
    parser.add_argument("--check-connection", action="store_true", help="Check SQL Server connectivity & DW objects")
    args = parser.parse_args()

    ml_root = Path(__file__).resolve().parent.parent
    if args.check_connection:
        eng = create_sqlserver_engine()
        print(check_sql_connection(eng))
    else:
        prepare_and_export(ml_dir=ml_root, source=args.source, dry_run=args.dry_run)
