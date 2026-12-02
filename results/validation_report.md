# Star Schema Database Validation & Analytical Query Results

- **Validation Engine:** SQLite 3.51.2
- **Custom B-Tree Indexes Verified:** 13 (`idx_date_date, idx_date_year_month, idx_fact_date_key, idx_fact_date_product, idx_fact_product_key, idx_fact_product_store, idx_fact_stock_status, idx_fact_store_key, idx_fact_supplier_key, idx_fact_transaction_date, idx_product_category, idx_store_location, idx_store_type`)
- **Foreign Key Violations (`PRAGMA foreign_key_check`):** 0
- **Full 5-Table Star Join Row Count:** 811

## Table Row Counts

| Table | Verified Row Count |
|---|---:|
| `dim_date` | 30 |
| `dim_product` | 10 |
| `dim_store` | 3 |
| `dim_supplier` | 5 |
| `fact_inventory` | 811 |

## Analytical Query 1 (6 rows)

| store_name      |   year |   month | month_name   |   total_revenue |   total_quantity_sold |   transaction_count |
|:----------------|-------:|--------:|:-------------|----------------:|----------------------:|--------------------:|
| Downtown Branch |   2025 |      11 | November     |        451778   |                  2354 |                 238 |
| Suburban Mall   |   2025 |      11 | November     |        428044   |                  2159 |                 239 |
| Airport Store   |   2025 |      11 | November     |        410224   |                  2189 |                 251 |
| Downtown Branch |   2025 |      12 | December     |         57371.3 |                   267 |                  30 |
| Airport Store   |   2025 |      12 | December     |         54786.5 |                   247 |                  29 |
| Suburban Mall   |   2025 |      12 | December     |         35354.6 |                   244 |                  24 |

## Analytical Query 2 (15 rows)

| category    | product_name   | store_name      |   quantity_on_hand |   reorder_level |   units_short | stock_status   |
|:------------|:---------------|:----------------|-------------------:|----------------:|--------------:|:---------------|
| Accessories | Keyboard       | Suburban Mall   |                  0 |              28 |            28 | Low Stock      |
| Electronics | Monitor        | Suburban Mall   |                  1 |              29 |            28 | Low Stock      |
| Electronics | External SSD   | Airport Store   |                  1 |              29 |            28 | Low Stock      |
| Accessories | Keyboard       | Downtown Branch |                  2 |              29 |            27 | Low Stock      |
| Electronics | Laptop         | Airport Store   |                  3 |              29 |            26 | Low Stock      |
| Accessories | Keyboard       | Suburban Mall   |                  4 |              29 |            25 | Low Stock      |
| Furniture   | Desk Lamp      | Airport Store   |                  2 |              27 |            25 | Low Stock      |
| Accessories | Phone Charger  | Suburban Mall   |                  4 |              28 |            24 | Low Stock      |
| Accessories | Headphones     | Downtown Branch |                  5 |              29 |            24 | Low Stock      |
| Accessories | Mouse          | Suburban Mall   |                  5 |              28 |            23 | Low Stock      |
| Electronics | External SSD   | Airport Store   |                  1 |              24 |            23 | Low Stock      |
| Electronics | Monitor        | Suburban Mall   |                  2 |              25 |            23 | Low Stock      |
| Electronics | External SSD   | Suburban Mall   |                  6 |              29 |            23 | Low Stock      |
| Electronics | External SSD   | Suburban Mall   |                  6 |              29 |            23 | Low Stock      |
| Accessories | USB Cable      | Downtown Branch |                  2 |              24 |            22 | Low Stock      |

## Analytical Query 3 (10 rows)

| product_name   | category    |   total_units_sold |   total_revenue |   avg_revenue_per_transaction |   transaction_count |
|:---------------|:------------|-------------------:|----------------:|------------------------------:|--------------------:|
| Laptop         | Electronics |                732 |        658793   |                       7660.38 |                  86 |
| Monitor        | Electronics |                772 |        308792   |                       3590.61 |                  86 |
| External SSD   | Electronics |                745 |        134093   |                       1697.37 |                  79 |
| Headphones     | Accessories |                831 |        124642   |                       1501.71 |                  83 |
| Webcam         | Electronics |                802 |         72172   |                        913.57 |                  79 |
| Keyboard       | Accessories |                751 |         60072.5 |                        741.64 |                  81 |
| Desk Lamp      | Furniture   |                681 |         31319.2 |                        396.45 |                  79 |
| Mouse          | Accessories |                744 |         22312.6 |                        278.91 |                  80 |
| Phone Charger  | Accessories |                596 |         14894   |                        190.95 |                  78 |
| USB Cable      | Accessories |                806 |         10469.9 |                        130.87 |                  80 |

## Analytical Query 4 (3 rows)

| category    |   total_transactions |   low_stock_events |   low_stock_pct |   category_revenue |
|:------------|---------------------:|-------------------:|----------------:|-------------------:|
| Electronics |                  330 |                 70 |           21.21 |        1.17385e+06 |
| Accessories |                  402 |                 74 |           18.41 |   232391           |
| Furniture   |                   79 |                 12 |           15.19 |    31319.2         |

## Analytical Query 5 (5 rows)

| supplier_id   | supplier_name   |   total_shipments |   total_units_on_hand |   total_units_sold |   total_revenue |
|:--------------|:----------------|------------------:|----------------------:|-------------------:|----------------:|
| SUP03         | Supplier SUP03  |               171 |                  8499 |               1688 |          328987 |
| SUP01         | Supplier SUP01  |               169 |                  7700 |               1481 |          320232 |
| SUP04         | Supplier SUP04  |               162 |                  8316 |               1342 |          293812 |
| SUP05         | Supplier SUP05  |               157 |                  8288 |               1503 |          258544 |
| SUP02         | Supplier SUP02  |               152 |                  7372 |               1446 |          235985 |
