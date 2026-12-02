-- ============================================================================
-- STAR SCHEMA FOR RETAIL INVENTORY ANALYTICS
-- Target Dialect: PostgreSQL
-- ============================================================================

DROP TABLE IF EXISTS fact_inventory CASCADE;
DROP TABLE IF EXISTS dim_date CASCADE;
DROP TABLE IF EXISTS dim_product CASCADE;
DROP TABLE IF EXISTS dim_store CASCADE;
DROP TABLE IF EXISTS dim_supplier CASCADE;

-- ============================================================================
-- DIMENSION TABLES
-- ============================================================================

CREATE TABLE dim_date (
    date_key INTEGER PRIMARY KEY,
    date DATE NOT NULL UNIQUE,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL,
    month INTEGER NOT NULL,
    day INTEGER NOT NULL,
    day_of_week INTEGER NOT NULL,
    week_of_year INTEGER NOT NULL,
    month_name VARCHAR(20),
    quarter_name VARCHAR(10),
    is_weekend BOOLEAN,
    CONSTRAINT chk_quarter CHECK (quarter BETWEEN 1 AND 4),
    CONSTRAINT chk_month CHECK (month BETWEEN 1 AND 12),
    CONSTRAINT chk_day CHECK (day BETWEEN 1 AND 31),
    CONSTRAINT chk_day_of_week CHECK (day_of_week BETWEEN 0 AND 6)
);

CREATE TABLE dim_product (
    product_key INTEGER PRIMARY KEY,
    product_id VARCHAR(10) NOT NULL UNIQUE,
    product_name VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,
    unit_price DECIMAL(10, 2) NOT NULL,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    modified_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_unit_price CHECK (unit_price >= 0)
);

CREATE TABLE dim_store (
    store_key INTEGER PRIMARY KEY,
    store_id VARCHAR(10) NOT NULL UNIQUE,
    store_name VARCHAR(100) NOT NULL,
    location VARCHAR(200) NOT NULL,
    store_type VARCHAR(50) NOT NULL,
    opened_date DATE,
    region VARCHAR(50),
    city VARCHAR(100),
    state VARCHAR(50),
    zip_code VARCHAR(20),
    manager_name VARCHAR(100),
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    modified_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE dim_supplier (
    supplier_key INTEGER PRIMARY KEY,
    supplier_id VARCHAR(10) NOT NULL UNIQUE,
    supplier_name VARCHAR(100) NOT NULL,
    contact_person VARCHAR(100),
    email VARCHAR(100),
    phone VARCHAR(20),
    address VARCHAR(200),
    city VARCHAR(100),
    country VARCHAR(50),
    rating DECIMAL(3, 2),
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    modified_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_rating CHECK (rating IS NULL OR rating BETWEEN 0 AND 5)
);

-- ============================================================================
-- FACT TABLE
-- ============================================================================

CREATE TABLE fact_inventory (
    inventory_key SERIAL PRIMARY KEY,
    transaction_id VARCHAR(20) NOT NULL UNIQUE,
    date_key INTEGER NOT NULL,
    product_key INTEGER NOT NULL,
    store_key INTEGER NOT NULL,
    supplier_key INTEGER NOT NULL,

    -- Additive / Semi-Additive Measures
    quantity_on_hand INTEGER NOT NULL DEFAULT 0,
    quantity_sold INTEGER NOT NULL DEFAULT 0,
    reorder_level INTEGER NOT NULL DEFAULT 0,
    revenue DECIMAL(12, 2) NOT NULL DEFAULT 0,

    -- Derived Measures & Flags
    stock_status VARCHAR(20),
    days_of_supply DECIMAL(6, 2),
    stockout_flag BOOLEAN DEFAULT FALSE,

    -- Audit Metadata
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    modified_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Foreign Key Constraints
    CONSTRAINT fk_date FOREIGN KEY (date_key)
        REFERENCES dim_date(date_key) ON DELETE CASCADE,
    CONSTRAINT fk_product FOREIGN KEY (product_key)
        REFERENCES dim_product(product_key) ON DELETE CASCADE,
    CONSTRAINT fk_store FOREIGN KEY (store_key)
        REFERENCES dim_store(store_key) ON DELETE CASCADE,
    CONSTRAINT fk_supplier FOREIGN KEY (supplier_key)
        REFERENCES dim_supplier(supplier_key) ON DELETE CASCADE,

    -- Domain Check Constraints
    CONSTRAINT chk_quantity_on_hand CHECK (quantity_on_hand >= 0),
    CONSTRAINT chk_quantity_sold CHECK (quantity_sold >= 0),
    CONSTRAINT chk_revenue CHECK (revenue >= 0)
);

-- ============================================================================
-- 13 B-TREE INDEXES FOR ANALYTICAL QUERY OPTIMIZATION
-- ============================================================================

-- Dimension Indexes (5)
CREATE INDEX idx_date_date ON dim_date(date);
CREATE INDEX idx_date_year_month ON dim_date(year, month);
CREATE INDEX idx_product_category ON dim_product(category);
CREATE INDEX idx_store_location ON dim_store(location);
CREATE INDEX idx_store_type ON dim_store(store_type);

-- Fact Table Single-Column & Composite Indexes (8)
CREATE INDEX idx_fact_date_key ON fact_inventory(date_key);
CREATE INDEX idx_fact_product_key ON fact_inventory(product_key);
CREATE INDEX idx_fact_store_key ON fact_inventory(store_key);
CREATE INDEX idx_fact_supplier_key ON fact_inventory(supplier_key);
CREATE INDEX idx_fact_stock_status ON fact_inventory(stock_status);
CREATE INDEX idx_fact_transaction_date ON fact_inventory(date_key, store_key);
CREATE INDEX idx_fact_product_store ON fact_inventory(product_key, store_key);
CREATE INDEX idx_fact_date_product ON fact_inventory(date_key, product_key);
