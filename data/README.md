# Dataset Information

## Raw Input Files (`data/raw/`)

These are small, **simulated/synthetic** retail inventory files created for academic dimensional modeling and ETL validation (containing zero customer PII or proprietary company records):

- `raw_inventory_data.csv` — 821 simulated store inventory & sales transaction rows (Nov 4, 2025 – Dec 3, 2025), intentionally containing 10 exact duplicate transactions and missing stock/sales counts for ETL cleansing validation.
- `product_master.csv` — 10 synthetic SKUs across 3 categories (`Electronics`, `Accessories`, `Furniture`).
- `store_master.csv` — 3 synthetic retail store locations (`Downtown Branch`, `Suburban Mall`, `Airport Store`).

## Processed Outputs (`data/processed/`)

Generated locally by running `python src/etl_pipeline.py` (ignored in git via `.gitignore`):
- `dim_date.csv` (30 rows)
- `dim_product.csv` (10 rows)
- `dim_store.csv` (3 rows)
- `dim_supplier.csv` (5 rows)
- `fact_inventory.csv` (811 rows)
