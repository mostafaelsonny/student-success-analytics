"""
Automated SQL Server Export Script for Day 28 Early Risk Predictions.
Task ID: BI-31 (Day 6)
Component: 04_Machine_Learning/src/export_predictions_to_sql.py
"""

import argparse
import logging
import os
import urllib.parse
from pathlib import Path
from typing import Optional

import joblib
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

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


def create_sqlserver_engine(
    server: Optional[str] = None,
    database: Optional[str] = None,
    driver: Optional[str] = None,
) -> Engine:
    """Creates a SQLAlchemy engine for SQL Server using pyodbc."""
    srv = server or os.getenv("SQL_SERVER_HOST", "localhost")
    db = database or os.getenv("SQL_SERVER_DB", "StudentAnalytics_DW")
    drv = driver or os.getenv("SQL_SERVER_DRIVER", "ODBC Driver 17 for SQL Server")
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


def export_dataframe_to_sql(
    sql_df: pd.DataFrame,
    engine: Engine,
    table_name: str = "ML_Predictions",
    schema: Optional[str] = "dbo",
    chunksize: int = 5000,
) -> int:
    """
    Writes ML_Predictions DataFrame to SQL using to_sql(method='multi', chunksize=5000)
    and reconciles the inserted row count.
    """
    assert sql_df["risk_probability"].notnull().all(), "NULL risk_probability cannot be exported!"
    assert sql_df["risk_probability"].between(0.0, 1.0).all(), "risk_probability out of bounds!"

    dialect = engine.dialect.name
    if dialect == "mssql":
        with engine.begin() as conn:
            conn.execute(text(SQL_CREATE_ML_PREDICTIONS))
            conn.execute(text(f"TRUNCATE TABLE {schema}.{table_name};"))
        sql_df.to_sql(
            name=table_name,
            con=engine,
            schema=schema,
            if_exists="append",
            index=False,
            method="multi",
            chunksize=chunksize,
        )
        qualified = f"{schema}.{table_name}"
    else:
        # Fallback for SQLite / unit-test engines
        sql_df.to_sql(
            name=table_name,
            con=engine,
            if_exists="replace",
            index=False,
            method="multi",
            chunksize=chunksize,
        )
        qualified = table_name

    with engine.connect() as conn:
        db_count = int(conn.execute(text(f"SELECT COUNT(*) FROM {qualified};")).scalar())

    assert db_count == len(sql_df), (
        f"Row count mismatch after export: DB={db_count} vs DataFrame={len(sql_df)}"
    )
    logger.info("Reconciled %s rows in %s.", f"{db_count:,}", qualified)
    return db_count


def prepare_and_export(
    ml_dir: Path,
    dry_run: bool = False,
) -> pd.DataFrame:
    """Prepares SHAP-enriched SQL-ready predictions and optionally exports to SQL Server."""
    feature_matrix = pd.read_csv(ml_dir / "data" / "processed" / "day28_feature_matrix.csv")
    predictions_df = pd.read_csv(ml_dir / "data" / "processed" / "predictions_day28.csv")
    pipeline = joblib.load(ml_dir / "models" / "final_risk_model.joblib")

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
        engine = create_sqlserver_engine()
        export_dataframe_to_sql(sql_df, engine=engine)

    return sql_df


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export Day 28 ML Predictions to SQL Server")
    parser.add_argument("--dry-run", action="store_true", help="Generate SQL-ready CSV & SHAP without DB write")
    args = parser.parse_args()

    ml_root = Path(__file__).resolve().parent.parent
    prepare_and_export(ml_dir=ml_root, dry_run=args.dry_run)
