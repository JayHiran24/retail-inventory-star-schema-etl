"""Unit and end-to-end tests for Retail Inventory Star Schema ETL & SQL validation."""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from etl_pipeline import (  # noqa: E402
    create_derived_columns,
    handle_duplicates,
    handle_missing_values,
    run_etl,
)
from load_and_validate_db import load_into_sqlite, write_validation_report  # noqa: E402


def test_handle_duplicates_and_missing_values():
    df = pd.DataFrame(
        {
            "transaction_id": ["T1", "T1", "T2", "T3"],
            "date": ["2025-11-04", "2025-11-04", "2025-11-05", "2025-11-05"],
            "product_id": ["P1", "P1", "P1", "P1"],
            "store_id": ["S1", "S1", "S1", "S1"],
            "supplier_id": ["SUP1", "SUP1", "SUP1", "SUP1"],
            "quantity_on_hand": [10.0, 10.0, None, 20.0],
            "quantity_sold": [2.0, 2.0, None, 4.0],
            "reorder_level": [15, 15, 15, 15],
        }
    )
    audit: dict = {}
    deduped = handle_duplicates(df, audit)
    assert len(deduped) == 3
    assert audit["duplicates_removed"] == 1
    assert audit["duplicate_transaction_ids"] == ["T1"]

    imputed = handle_missing_values(deduped, audit)
    # Product P1 median of [10.0, 20.0] is 15.0
    assert imputed.loc[imputed["transaction_id"] == "T2", "quantity_on_hand"].iloc[0] == pytest.approx(15.0)
    assert imputed.loc[imputed["transaction_id"] == "T2", "quantity_sold"].iloc[0] == pytest.approx(0.0)


def test_create_derived_columns():
    df = pd.DataFrame(
        {
            "transaction_id": ["T1", "T2"],
            "product_id": ["P1", "P1"],
            "quantity_on_hand": [0, 25],
            "quantity_sold": [0, 5],
            "reorder_level": [10, 10],
        }
    )
    products = pd.DataFrame({"product_id": ["P1"], "unit_price": [100.0]})
    out = create_derived_columns(df, products)
    assert out["stock_status"].tolist() == ["Low Stock", "Adequate"]
    assert out["stockout_flag"].tolist() == [1, 0]
    assert out["revenue"].tolist() == [0.0, 500.0]
    assert pd.isna(out["days_of_supply"].iloc[0])
    assert out["days_of_supply"].iloc[1] == pytest.approx(5.0)


def test_full_etl_and_sqlite_validation(tmp_path: Path):
    processed_dir = tmp_path / "processed"
    db_path = tmp_path / "retail_test.db"
    results_dir = tmp_path / "results"

    audit = run_etl(REPO_ROOT / "data" / "raw", processed_dir)
    assert audit["raw_inventory_rows"] == 821
    assert audit["duplicates_removed"] == 10
    assert audit["output_counts"]["fact_inventory"] == 811
    assert audit["output_counts"]["dim_product"] == 10
    assert audit["output_counts"]["dim_store"] == 3
    assert audit["output_counts"]["dim_supplier"] == 5

    validation = load_into_sqlite(REPO_ROOT, db_path, processed_dir=processed_dir)
    assert validation["custom_index_count"] == 13
    assert validation["foreign_key_violations"] == 0
    assert validation["full_star_join_row_count"] == 811
    assert len(validation["analytical_queries"]) == 5

    write_validation_report(validation, results_dir)
    assert (results_dir / "query_results.json").exists()
    assert (results_dir / "validation_report.md").exists()

    parsed = json.loads((results_dir / "query_results.json").read_text(encoding="utf-8"))
    assert parsed["table_counts"]["fact_inventory"] == 811

    # Verify SQLite CHECK constraint rejects negative quantity_on_hand
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO fact_inventory (
                    transaction_id, date_key, product_key, store_key, supplier_key,
                    quantity_on_hand, quantity_sold, reorder_level, revenue
                ) VALUES ('T_BAD', 1, 1, 1, 1, -1, 0, 5, 0.0);
                """
            )
    finally:
        conn.close()
