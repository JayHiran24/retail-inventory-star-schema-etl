# Retail Inventory Star Schema Design & Python ETL Pipeline

## 1. Project Overview

This repository implements a dimensional **Star Schema Data Warehouse** (PostgreSQL DDL + SQLite validation mirror) and an automated **Python ETL pipeline** for retail inventory and sales analytics. It transforms raw store transaction extracts and master reference tables into a normalized dimensional model (`dim_date`, `dim_product`, `dim_store`, `dim_supplier`, `fact_inventory`), validates referential integrity and constraints, and executes analytical SQL queries across a populated database.

> **Scope Note:** This is a schema design, ETL engineering, and local SQL validation project built on a controlled simulated dataset (821 raw transactions, 10 products, 3 stores). It is not a production enterprise data warehouse.

## 2. Problem Statement

Store-level inventory tracking often relies on fragmented spreadsheets with duplicate transaction exports, missing stock or sales counts, inconsistent data types, and no centralized relational schema. Without a clean dimensional model and automated quality gates, analysts cannot reliably compute store revenue, identify stockout risks, or track supplier performance.

## 3. Project Objectives

- Design a normalized **Star Schema** separating descriptive dimensions from additive/semi-additive inventory facts with surrogate keys, foreign-key constraints, domain `CHECK` checks, and B-tree indexes.
- Build a modular **Python ETL pipeline** (`pandas`, `numpy`) that deduplicates raw transactions, applies domain-appropriate missing-value imputation, enforces types and value ranges, checks referential integrity, and computes business KPIs.
- Validate the full schema end-to-end by loading processed tables into an active relational database engine and executing analytical SQL queries with zero foreign-key violations.

## 4. Dataset Source, Size & Licensing

- **Origin:** Academic coursework simulation dataset created for dimensional modeling and ETL validation (`data/raw/`). Contains zero real customer PII or proprietary company records.
- **Input Files:**
  - `data/raw/raw_inventory_data.csv` — `821` transaction records (`8` columns) spanning November 4, 2025 to December 3, 2025.
  - `data/raw/product_master.csv` — `10` synthetic SKUs across 3 categories (`Electronics`, `Accessories`, `Furniture`).
  - `data/raw/store_master.csv` — `3` synthetic store locations (`Downtown Branch` New York, `Suburban Mall` Los Angeles, `Airport Store` Chicago).
- **Licensing:** Synthetic educational dataset included in `data/raw/` for full reproducibility.

## 5. Data Preprocessing & Feature Engineering

The 6-stage transformation pipeline in [`src/etl_pipeline.py`](src/etl_pipeline.py) processes `821` raw records into `811` clean fact records:

1. **Deduplication (`821 → 811`):** Identified and removed exactly **10 duplicate rows** (`transaction_id`s: `T0788, T0104, T0029, T0295, T0091, T0708, T0083, T0241, T0499, T0398`) using `drop_duplicates(keep='first')`.
2. **Missing-Value Imputation:** Of the `47` raw missing `quantity_on_hand` values (`1` inside the removed duplicates), the remaining **46** were imputed using **product-grouped median** stock levels. All **18** missing `quantity_sold` values were imputed with **0** (no recorded sale).
3. **Type Enforcement:** Normalized `date` strings to calendar dates and cast `quantity_on_hand`, `quantity_sold`, and `reorder_level` to integers.
4. **Range Validation:** Verified `quantity_on_hand >= 0` and `quantity_sold >= 0` (`0` negative records found).
5. **Referential Integrity Checks:** Verified all `product_id` and `store_id` keys exist in `product_master.csv` and `store_master.csv` (`0` orphan references).
6. **Derived KPIs & Surrogate Keys:** Computed `stock_status` (`Low Stock` when `quantity_on_hand < reorder_level`, else `Adequate`), `revenue` (`quantity_sold * unit_price`), `stockout_flag`, `days_of_supply`, and integer surrogate keys (`date_key`, `product_key`, `store_key`, `supplier_key`).

## 6. Technical Implementation

- **ETL Pipeline ([`src/etl_pipeline.py`](src/etl_pipeline.py)):** Modular Extract-Transform-Load Python script with structured logging and automated JSON audit output (`data/processed/etl_audit.json`).
- **PostgreSQL Star Schema ([`sql/star_schema_ddl.sql`](sql/star_schema_ddl.sql)):** Production-target DDL defining 4 dimension tables, 1 central fact table, `ON DELETE CASCADE` foreign keys, domain `CHECK` constraints, and **13 B-tree indexes**.
- **SQLite Testing Mirror ([`sql/sqlite_schema_ddl.sql`](sql/sqlite_schema_ddl.sql)):** Zero-dependency local relational DDL mirroring the PostgreSQL schema, `CHECK` constraints, `FOREIGN KEY` enforcement (`PRAGMA foreign_keys = ON`), and all **13 B-tree indexes** for automated verification when PostgreSQL Server is unavailable.
- **Database Loader & Query Runner ([`src/load_and_validate_db.py`](src/load_and_validate_db.py)):** Creates the schema, loads all 5 CSVs, verifies row counts, indexes, foreign-key integrity, and 5-table joins, runs [`sql/analytical_queries.sql`](sql/analytical_queries.sql), and writes [`results/validation_report.md`](results/validation_report.md).

## 7. Database Architecture

```text
                       dim_date (30 rows)
                              │
                              │ date_key
                              ▼
dim_product (10 rows) ──▶ fact_inventory (811 rows) ◀── dim_supplier (5 rows)
                              ▲
                              │ store_key
                       dim_store (3 rows)
```

- **13 Verified B-Tree Indexes:**
  - Dimension indexes (`5`): `idx_date_date`, `idx_date_year_month`, `idx_product_category`, `idx_store_location`, `idx_store_type`.
  - Fact indexes (`8`): `idx_fact_date_key`, `idx_fact_product_key`, `idx_fact_store_key`, `idx_fact_supplier_key`, `idx_fact_stock_status`, `idx_fact_transaction_date`, `idx_fact_product_store`, `idx_fact_date_product`.

## 8. Evaluation & Validation Methodology

End-to-end validation runs after ETL export by executing the full DDL + CSV load + SQL query suite against **SQLite 3.51.2** with strict foreign-key enforcement (`PRAGMA foreign_keys = ON`):
- Table row count reconciliation (`821 raw -> 811 clean fact rows`).
- Index inspection (`sqlite_master` confirming 13 custom `idx_*` indexes).
- Foreign-key integrity audit (`PRAGMA foreign_key_check` returning `0` violations).
- Full 5-table star join verification (`811` matched rows).
- Execution of all 5 analytical SQL queries in [`sql/analytical_queries.sql`](sql/analytical_queries.sql).

## 9. Verified Results

- **Row Counts:** `dim_date`: `30` | `dim_product`: `10` | `dim_store`: `3` | `dim_supplier`: `5` | `fact_inventory`: `811`.
- **Total Verified Revenue:** `$1,437,559.40` across `7,460` units sold and `156` low-stock events (`19.24%` of transactions).
- **Sample Output — Category Health (Query 4):**

| Category | Transactions | Low-Stock Events | Low-Stock % | Category Revenue |
|---|---:|---:|---:|---:|
| Electronics | 330 | 70 | 21.21% | \$1,173,849.49 |
| Accessories | 402 | 74 | 18.41% | \$232,390.72 |
| Furniture | 79 | 12 | 15.19% | \$31,319.19 |

- **Sample Output — Top 3 Products by Revenue (Query 3):**
  1. `Laptop` (`Electronics`): `732` units, `\$658,792.68`
  2. `Monitor` (`Electronics`): `772` units, `\$308,792.28`
  3. `External SSD` (`Electronics`): `745` units, `\$134,092.55`

Full query outputs are documented in [`results/validation_report.md`](results/validation_report.md).

## 10. Installation

```bash
python -m venv .venv
.venv\Scripts\activate      # Windows PowerShell
pip install -r requirements.txt
```

## 11. How to Run

1. Run the Python ETL pipeline to cleanse raw data and export normalized star-schema CSVs:
   ```bash
   python src/etl_pipeline.py
   ```
2. Load the schema, verify constraints/indexes, and execute all 5 analytical SQL queries:
   ```bash
   python src/load_and_validate_db.py
   ```
3. *(Optional PostgreSQL Deployment)* Load `sql/star_schema_ddl.sql`, import `data/processed/*.csv` via `\copy`, and run `sql/analytical_queries.sql` in `psql`.

## 12. Running Tests

Run the unit and end-to-end SQLite schema/query tests with `pytest`:

```bash
pytest -v
```

## 13. Directory Structure

```text
retail-inventory-star-schema-etl/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   ├── README.md
│   ├── raw/
│   │   ├── raw_inventory_data.csv
│   │   ├── product_master.csv
│   │   └── store_master.csv
│   └── processed/                  # Generated locally by etl_pipeline.py
├── sql/
│   ├── star_schema_ddl.sql         # PostgreSQL DDL (5 tables + 13 indexes)
│   ├── sqlite_schema_ddl.sql       # SQLite testing mirror
│   └── analytical_queries.sql      # Executable analytical SQL queries
├── src/
│   ├── etl_pipeline.py             # 6-stage Python ETL script
│   └── load_and_validate_db.py     # Local SQL loader, constraint check & query runner
├── tests/
│   └── test_etl_and_sql.py         # Unit & end-to-end SQLite validation tests
└── results/
    ├── validation_report.md
    └── query_results.json
```

## 14. Limitations

- **Simulated Dataset Size:** `821` transactions across `10` products and `3` stores is a small synthetic dataset designed to validate schema integrity and ETL rules rather than query latency at multi-million-row warehouse scale.
- **Local Validation Engine:** Automated end-to-end SQL execution in this repository was verified on **SQLite 3.51.2** (mirroring the PostgreSQL DDL) because a local PostgreSQL Server instance was not installed in the validation environment.
- **Static Snapshot Load:** Currently implements full batch table refreshes (`DROP` / reload) rather than incremental Type-2 Slowly Changing Dimensions (SCD2) or CDC streaming.

## 14. Future Improvements

- Add a `psycopg2` / `SQLAlchemy` loader flag in `src/load_and_validate_db.py` with Docker Compose PostgreSQL integration testing.
- Implement SCD Type 2 history tracking on `dim_product` (unit price changes) and `dim_store`.
- Add `pytest` unit tests for deduplication, grouped-median imputation, and negative-value rejection rules.
