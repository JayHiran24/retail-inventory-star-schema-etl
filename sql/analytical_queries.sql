-- ============================================================================
-- EXECUTABLE ANALYTICAL QUERIES FOR RETAIL INVENTORY STAR SCHEMA
-- Compatible with PostgreSQL and SQLite
-- ============================================================================

-- Query 1: Total revenue and units sold by store and month
SELECT
    s.store_name,
    d.year,
    d.month,
    d.month_name,
    ROUND(SUM(f.revenue), 2) AS total_revenue,
    SUM(f.quantity_sold) AS total_quantity_sold,
    COUNT(DISTINCT f.transaction_id) AS transaction_count
FROM fact_inventory f
JOIN dim_store s ON f.store_key = s.store_key
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY s.store_name, d.year, d.month, d.month_name
ORDER BY d.year, d.month, total_revenue DESC;

-- Query 2: Top 15 most severe low-stock alerts by category and store
SELECT
    p.category,
    p.product_name,
    s.store_name,
    f.quantity_on_hand,
    f.reorder_level,
    (f.reorder_level - f.quantity_on_hand) AS units_short,
    f.stock_status
FROM fact_inventory f
JOIN dim_product p ON f.product_key = p.product_key
JOIN dim_store s ON f.store_key = s.store_key
WHERE f.stock_status = 'Low Stock'
ORDER BY units_short DESC, p.category, f.quantity_on_hand
LIMIT 15;

-- Query 3: Top selling products by revenue
SELECT
    p.product_name,
    p.category,
    SUM(f.quantity_sold) AS total_units_sold,
    ROUND(SUM(f.revenue), 2) AS total_revenue,
    ROUND(AVG(f.revenue), 2) AS avg_revenue_per_transaction,
    COUNT(DISTINCT f.transaction_id) AS transaction_count
FROM fact_inventory f
JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.product_name, p.category
ORDER BY total_revenue DESC
LIMIT 10;

-- Query 4: Category inventory health and low-stock rate
SELECT
    p.category,
    COUNT(*) AS total_transactions,
    SUM(CASE WHEN f.stock_status = 'Low Stock' THEN 1 ELSE 0 END) AS low_stock_events,
    ROUND(100.0 * SUM(CASE WHEN f.stock_status = 'Low Stock' THEN 1 ELSE 0 END) / COUNT(*), 2) AS low_stock_pct,
    ROUND(SUM(f.revenue), 2) AS category_revenue
FROM fact_inventory f
JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.category
ORDER BY category_revenue DESC;

-- Query 5: Supplier transaction volume and revenue contribution
SELECT
    sup.supplier_id,
    sup.supplier_name,
    COUNT(*) AS total_shipments,
    SUM(f.quantity_on_hand) AS total_units_on_hand,
    SUM(f.quantity_sold) AS total_units_sold,
    ROUND(SUM(f.revenue), 2) AS total_revenue
FROM fact_inventory f
JOIN dim_supplier sup ON f.supplier_key = sup.supplier_key
GROUP BY sup.supplier_id, sup.supplier_name
ORDER BY total_revenue DESC;
