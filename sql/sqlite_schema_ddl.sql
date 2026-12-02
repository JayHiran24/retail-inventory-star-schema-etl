-- ============================================================================
-- STAR SCHEMA FOR RETAIL INVENTORY ANALYTICS
-- Local Testing Dialect: SQLite 3 (mirrors PostgreSQL star_schema_ddl.sql)
-- ============================================================================

PRAGMA foreign_keys = OFF;

DROP TABLE IF EXISTS fact_inventory;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_store;
DROP TABLE IF EXISTS dim_supplier;

PRAGMA foreign_keys = ON;

CREATE TABLE dim_date (
    date_key INTEGER PRIMARY KEY,
    date TEXT NOT NULL UNIQUE,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL,
    month INTEGER NOT NULL,
    day INTEGER NOT NULL,
    day_of_week INTEGER NOT NULL,
    week_of_year INTEGER NOT NULL,
    month_name TEXT,
    quarter_name TEXT,
    is_weekend INTEGER,
    CONSTRAINT chk_quarter CHECK (quarter BETWEEN 1 AND 4),
    CONSTRAINT chk_month CHECK (month BETWEEN 1 AND 12),
    CONSTRAINT chk_day CHECK (day BETWEEN 1 AND 31),
    CONSTRAINT chk_day_of_week CHECK (day_of_week BETWEEN 0 AND 6)
);

CREATE TABLE dim_product (
    product_key INTEGER PRIMARY KEY,
    product_id TEXT NOT NULL UNIQUE,
    product_name TEXT NOT NULL,
    category TEXT NOT NULL,
    unit_price REAL NOT NULL,
    created_date TEXT DEFAULT CURRENT_TIMESTAMP,
    modified_date TEXT DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_unit_price CHECK (unit_price >= 0)
);

CREATE TABLE dim_store (
    store_key INTEGER PRIMARY KEY,
    store_id TEXT NOT NULL UNIQUE,
    store_name TEXT NOT NULL,
    location TEXT NOT NULL,
    store_type TEXT NOT NULL,
    opened_date TEXT,
    region TEXT,
    city TEXT,
    state TEXT,
    zip_code TEXT,
    manager_name TEXT,
    created_date TEXT DEFAULT CURRENT_TIMESTAMP,
    modified_date TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE dim_supplier (
    supplier_key INTEGER PRIMARY KEY,
    supplier_id TEXT NOT NULL UNIQUE,
    supplier_name TEXT NOT NULL,
    contact_person TEXT,
    email TEXT,
    phone TEXT,
    address TEXT,
    city TEXT,
    country TEXT,
    rating REAL,
    created_date TEXT DEFAULT CURRENT_TIMESTAMP,
    modified_date TEXT DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_rating CHECK (rating IS NULL OR rating BETWEEN 0 AND 5)
);

CREATE TABLE fact_inventory (
    inventory_key INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_id TEXT NOT NULL UNIQUE,
    date_key INTEGER NOT NULL,
    product_key INTEGER NOT NULL,
    store_key INTEGER NOT NULL,
    supplier_key INTEGER NOT NULL,
    quantity_on_hand INTEGER NOT NULL DEFAULT 0,
    quantity_sold INTEGER NOT NULL DEFAULT 0,
    reorder_level INTEGER NOT NULL DEFAULT 0,
    revenue REAL NOT NULL DEFAULT 0,
    stock_status TEXT,
    days_of_supply REAL,
    stockout_flag INTEGER DEFAULT 0,
    created_date TEXT DEFAULT CURRENT_TIMESTAMP,
    modified_date TEXT DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_date FOREIGN KEY (date_key) REFERENCES dim_date(date_key) ON DELETE CASCADE,
    CONSTRAINT fk_product FOREIGN KEY (product_key) REFERENCES dim_product(product_key) ON DELETE CASCADE,
    CONSTRAINT fk_store FOREIGN KEY (store_key) REFERENCES dim_store(store_key) ON DELETE CASCADE,
    CONSTRAINT fk_supplier FOREIGN KEY (supplier_key) REFERENCES dim_supplier(supplier_key) ON DELETE CASCADE,
    CONSTRAINT chk_quantity_on_hand CHECK (quantity_on_hand >= 0),
    CONSTRAINT chk_quantity_sold CHECK (quantity_sold >= 0),
    CONSTRAINT chk_revenue CHECK (revenue >= 0)
);

-- 13 B-Tree Indexes (identical names and column definitions to PostgreSQL DDL)
CREATE INDEX idx_date_date ON dim_date(date);
CREATE INDEX idx_date_year_month ON dim_date(year, month);
CREATE INDEX idx_product_category ON dim_product(category);
CREATE INDEX idx_store_location ON dim_store(location);
CREATE INDEX idx_store_type ON dim_store(store_type);

CREATE INDEX idx_fact_date_key ON fact_inventory(date_key);
CREATE INDEX idx_fact_product_key ON fact_inventory(product_key);
CREATE INDEX idx_fact_store_key ON fact_inventory(store_key);
CREATE INDEX idx_fact_supplier_key ON fact_inventory(supplier_key);
CREATE INDEX idx_fact_stock_status ON fact_inventory(stock_status);
CREATE INDEX idx_fact_transaction_date ON fact_inventory(date_key, store_key);
CREATE INDEX idx_fact_product_store ON fact_inventory(product_key, store_key);
CREATE INDEX idx_fact_date_product ON fact_inventory(date_key, product_key);
