#!/usr/bin/env python3
"""
Retail Inventory Star Schema ETL Pipeline.

Extracts raw inventory transactions, product master, and store master CSVs,
applies a 6-stage data-quality transformation pipeline (deduplication, grouped
median & zero imputation, type enforcement, range checks, referential integrity
validation, and derived KPI computation), and loads normalized dimension and fact
tables ready for PostgreSQL or SQLite ingestion.
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def extract_data(raw_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Extract raw inventory, product, and store CSV files."""
    logger.info("Starting EXTRACT phase from %s...", raw_dir)
    inventory_raw = pd.read_csv(raw_dir / "raw_inventory_data.csv")
    products_raw = pd.read_csv(raw_dir / "product_master.csv")
    stores_raw = pd.read_csv(raw_dir / "store_master.csv")
    logger.info(
        "Loaded %d inventory, %d product, and %d store records.",
        len(inventory_raw),
        len(products_raw),
        len(stores_raw),
    )
    return inventory_raw, products_raw, stores_raw


def handle_duplicates(df: pd.DataFrame, audit: dict) -> pd.DataFrame:
    """Identify and remove exact duplicate transaction rows."""
    dup_mask = df.duplicated(keep="first")
    dup_count = int(dup_mask.sum())
    dup_ids = df.loc[dup_mask, "transaction_id"].tolist()
    df_clean = df.drop_duplicates(keep="first").copy()
    audit["duplicates_removed"] = dup_count
    audit["duplicate_transaction_ids"] = dup_ids
    audit["rows_after_deduplication"] = int(len(df_clean))
    logger.info("Removed %d duplicate rows (%d -> %d).", dup_count, len(df), len(df_clean))
    return df_clean


def handle_missing_values(df: pd.DataFrame, audit: dict) -> pd.DataFrame:
    """Impute missing quantity_on_hand by product median and missing quantity_sold with zero."""
    missing_qoh = int(df["quantity_on_hand"].isna().sum())
    missing_qs = int(df["quantity_sold"].isna().sum())
    audit["missing_quantity_on_hand_post_dedup"] = missing_qoh
    audit["missing_quantity_sold_post_dedup"] = missing_qs

    df = df.copy()
    df["quantity_on_hand"] = df.groupby("product_id")["quantity_on_hand"].transform(
        lambda x: x.fillna(x.median())
    )
    df["quantity_sold"] = df["quantity_sold"].fillna(0)
    logger.info(
        "Imputed %d missing quantity_on_hand (product median) and %d missing quantity_sold (0).",
        missing_qoh,
        missing_qs,
    )
    return df


def validate_data_types(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize datetime and integer types."""
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"]).dt.normalize()
    df["quantity_on_hand"] = df["quantity_on_hand"].round().astype(int)
    df["quantity_sold"] = df["quantity_sold"].round().astype(int)
    df["reorder_level"] = df["reorder_level"].round().astype(int)
    return df


def validate_ranges(df: pd.DataFrame, audit: dict) -> pd.DataFrame:
    """Filter any out-of-range negative inventory or sales counts."""
    neg_qoh = int((df["quantity_on_hand"] < 0).sum())
    neg_qs = int((df["quantity_sold"] < 0).sum())
    audit["negative_quantity_on_hand"] = neg_qoh
    audit["negative_quantity_sold"] = neg_qs
    df_valid = df[(df["quantity_on_hand"] >= 0) & (df["quantity_sold"] >= 0)].copy()
    audit["rows_after_range_check"] = int(len(df_valid))
    return df_valid


def validate_referential_integrity(
    df: pd.DataFrame, products: pd.DataFrame, stores: pd.DataFrame, audit: dict
) -> pd.DataFrame:
    """Verify foreign-key membership against product and store master tables."""
    valid_products = set(products["product_id"])
    valid_stores = set(stores["store_id"])
    invalid_prod = int((~df["product_id"].isin(valid_products)).sum())
    invalid_store = int((~df["store_id"].isin(valid_stores)).sum())
    audit["invalid_product_refs"] = invalid_prod
    audit["invalid_store_refs"] = invalid_store
    df_valid = df[df["product_id"].isin(valid_products) & df["store_id"].isin(valid_stores)].copy()
    audit["rows_after_ri_check"] = int(len(df_valid))
    return df_valid


def create_derived_columns(df: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    """Compute stock_status, revenue, stockout_flag, and days_of_supply."""
    df = df.merge(products[["product_id", "unit_price"]], on="product_id", how="left")
    df["stock_status"] = np.where(df["quantity_on_hand"] < df["reorder_level"], "Low Stock", "Adequate")
    df["revenue"] = (df["quantity_sold"] * df["unit_price"]).round(2)
    df["stockout_flag"] = (df["quantity_on_hand"] == 0).astype(int)
    df["days_of_supply"] = np.where(
        df["quantity_sold"] > 0,
        np.round(df["quantity_on_hand"] / df["quantity_sold"], 2),
        None,
    )
    return df.drop(columns=["unit_price"])


def build_star_schema(
    df_clean: pd.DataFrame, products: pd.DataFrame, stores: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Generate normalized dimension and fact DataFrames with integer surrogate keys."""
    # Date Dimension
    date_dim = df_clean[["date"]].drop_duplicates().sort_values("date").reset_index(drop=True)
    date_dim["date_key"] = range(1, len(date_dim) + 1)
    dt = pd.to_datetime(date_dim["date"])
    date_dim["year"] = dt.dt.year
    date_dim["quarter"] = dt.dt.quarter
    date_dim["month"] = dt.dt.month
    date_dim["day"] = dt.dt.day
    date_dim["day_of_week"] = dt.dt.dayofweek
    date_dim["week_of_year"] = dt.dt.isocalendar().week.astype(int)
    date_dim["month_name"] = dt.dt.month_name()
    date_dim["quarter_name"] = "Q" + date_dim["quarter"].astype(str)
    date_dim["is_weekend"] = (date_dim["day_of_week"] >= 5).astype(int)
    date_dim["date"] = dt.dt.strftime("%Y-%m-%d")
    date_dim = date_dim[
        [
            "date_key",
            "date",
            "year",
            "quarter",
            "month",
            "day",
            "day_of_week",
            "week_of_year",
            "month_name",
            "quarter_name",
            "is_weekend",
        ]
    ]

    # Product Dimension
    product_dim = products.copy().sort_values("product_id").reset_index(drop=True)
    product_dim["product_key"] = range(1, len(product_dim) + 1)
    product_dim = product_dim[["product_key", "product_id", "product_name", "category", "unit_price"]]

    # Store Dimension
    store_dim = stores.copy().sort_values("store_id").reset_index(drop=True)
    store_dim["store_key"] = range(1, len(store_dim) + 1)
    loc_parts = store_dim["location"].str.split(", ", n=1, expand=True)
    store_dim["city"] = loc_parts[0]
    store_dim["state"] = loc_parts[1]
    store_dim = store_dim[["store_key", "store_id", "store_name", "location", "store_type", "city", "state"]]

    # Supplier Dimension
    supplier_dim = (
        pd.DataFrame({"supplier_id": sorted(df_clean["supplier_id"].unique())})
        .reset_index(drop=True)
    )
    supplier_dim["supplier_key"] = range(1, len(supplier_dim) + 1)
    supplier_dim["supplier_name"] = supplier_dim["supplier_id"].apply(lambda x: f"Supplier {x}")
    supplier_dim = supplier_dim[["supplier_key", "supplier_id", "supplier_name"]]

    # Fact Table
    fact = df_clean.copy()
    fact["date_str"] = pd.to_datetime(fact["date"]).dt.strftime("%Y-%m-%d")
    fact = fact.merge(date_dim[["date", "date_key"]], left_on="date_str", right_on="date", how="left")
    fact = fact.merge(product_dim[["product_id", "product_key"]], on="product_id", how="left")
    fact = fact.merge(store_dim[["store_id", "store_key"]], on="store_id", how="left")
    fact = fact.merge(supplier_dim[["supplier_id", "supplier_key"]], on="supplier_id", how="left")

    fact_inventory = fact[
        [
            "transaction_id",
            "date_key",
            "product_key",
            "store_key",
            "supplier_key",
            "quantity_on_hand",
            "quantity_sold",
            "reorder_level",
            "revenue",
            "stock_status",
            "days_of_supply",
            "stockout_flag",
        ]
    ].copy()

    return date_dim, product_dim, store_dim, supplier_dim, fact_inventory


def run_etl(raw_dir: Path, processed_dir: Path) -> dict:
    """Run full Extract-Transform-Load pipeline and persist normalized CSV outputs."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    inventory_raw, products_raw, stores_raw = extract_data(raw_dir)

    audit: dict = {
        "raw_inventory_rows": int(len(inventory_raw)),
        "raw_missing_quantity_on_hand": int(inventory_raw["quantity_on_hand"].isna().sum()),
        "raw_missing_quantity_sold": int(inventory_raw["quantity_sold"].isna().sum()),
        "raw_product_rows": int(len(products_raw)),
        "raw_store_rows": int(len(stores_raw)),
    }

    df_clean = handle_duplicates(inventory_raw, audit)
    df_clean = handle_missing_values(df_clean, audit)
    df_clean = validate_data_types(df_clean)
    df_clean = validate_ranges(df_clean, audit)
    df_clean = validate_referential_integrity(df_clean, products_raw, stores_raw, audit)
    df_clean = create_derived_columns(df_clean, products_raw)

    date_dim, product_dim, store_dim, supplier_dim, fact_inventory = build_star_schema(
        df_clean, products_raw, stores_raw
    )

    date_dim.to_csv(processed_dir / "dim_date.csv", index=False)
    product_dim.to_csv(processed_dir / "dim_product.csv", index=False)
    store_dim.to_csv(processed_dir / "dim_store.csv", index=False)
    supplier_dim.to_csv(processed_dir / "dim_supplier.csv", index=False)
    fact_inventory.to_csv(processed_dir / "fact_inventory.csv", index=False)

    audit["output_counts"] = {
        "dim_date": int(len(date_dim)),
        "dim_product": int(len(product_dim)),
        "dim_store": int(len(store_dim)),
        "dim_supplier": int(len(supplier_dim)),
        "fact_inventory": int(len(fact_inventory)),
    }
    audit["low_stock_rows"] = int((fact_inventory["stock_status"] == "Low Stock").sum())
    audit["total_revenue"] = float(fact_inventory["revenue"].sum().round(2))
    audit["total_units_sold"] = int(fact_inventory["quantity_sold"].sum())

    with open(processed_dir / "etl_audit.json", "w", encoding="utf-8") as fh:
        json.dump(audit, fh, indent=2)

    logger.info("ETL completed: %d raw -> %d clean fact rows.", audit["raw_inventory_rows"], len(fact_inventory))
    return audit


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Run Retail Inventory Star Schema ETL Pipeline.")
    parser.add_argument("--raw-dir", type=Path, default=repo_root / "data" / "raw")
    parser.add_argument("--processed-dir", type=Path, default=repo_root / "data" / "processed")
    args = parser.parse_args()
    run_etl(args.raw_dir, args.processed_dir)


if __name__ == "__main__":
    main()
