-- reporting_views.sql
-- Modular 3-CTE reporting views for SQLite (`data/warehouse.db`)
-- Follows the 3-CTE pattern: Base Query -> Aggregations -> Final Scored Results

DROP VIEW IF EXISTS vw_supplier_sla_report;
CREATE VIEW vw_supplier_sla_report AS
WITH base_po AS (
    SELECT
        p.po_id,
        p.order_date,
        p.supplier_id,
        s.supplier_name,
        s.supplier_tier,
        s.region AS supplier_region,
        s.target_otif,
        p.qty_ordered,
        p.qty_received,
        p.qty_defective,
        p.po_value_usd,
        p.delay_days,
        p.is_on_time,
        p.is_in_full,
        p.is_otif,
        p.expedite_freight_usd,
        p.stockout_margin_loss_usd,
        p.sla_penalty_owed_usd,
        p.sla_penalty_claimed_usd,
        p.unrecovered_penalty_usd,
        p.excess_ss_carrying_usd,
        p.total_leakage_usd
    FROM fact_purchase_orders p
    LEFT JOIN dim_suppliers s
        ON p.supplier_id = s.supplier_id
),
supplier_agg AS (
    SELECT
        supplier_id,
        supplier_name,
        supplier_tier,
        supplier_region,
        target_otif,
        COUNT(*) AS total_pos,
        SUM(po_value_usd) AS total_spend_usd,
        AVG(delay_days) AS avg_delay_days,
        AVG(is_on_time) AS on_time_rate,
        AVG(is_in_full) AS in_full_rate,
        AVG(is_otif) AS otif_rate,
        SUM(qty_defective) * 1.0 / NULLIF(SUM(qty_ordered), 0) AS defect_rate,
        SUM(expedite_freight_usd) AS expedite_freight_usd,
        SUM(stockout_margin_loss_usd) AS stockout_margin_loss_usd,
        SUM(sla_penalty_owed_usd) AS sla_penalty_owed_usd,
        SUM(sla_penalty_claimed_usd) AS sla_penalty_claimed_usd,
        SUM(unrecovered_penalty_usd) AS unrecovered_penalty_usd,
        SUM(excess_ss_carrying_usd) AS excess_ss_carrying_usd,
        SUM(total_leakage_usd) AS total_leakage_usd
    FROM base_po
    GROUP BY supplier_id, supplier_name, supplier_tier, supplier_region, target_otif
)
SELECT
    supplier_id,
    supplier_name,
    supplier_tier,
    supplier_region,
    total_pos,
    ROUND(total_spend_usd, 2) AS total_spend_usd,
    ROUND(avg_delay_days, 2) AS avg_delay_days,
    ROUND(on_time_rate * 100.0, 2) AS on_time_pct,
    ROUND(in_full_rate * 100.0, 2) AS in_full_pct,
    ROUND(otif_rate * 100.0, 2) AS otif_pct,
    ROUND(target_otif * 100.0, 1) AS target_otif_pct,
    ROUND(defect_rate * 100.0, 2) AS defect_pct,
    ROUND(expedite_freight_usd, 2) AS expedite_freight_usd,
    ROUND(stockout_margin_loss_usd, 2) AS stockout_margin_loss_usd,
    ROUND(sla_penalty_owed_usd, 2) AS sla_penalty_owed_usd,
    ROUND(sla_penalty_claimed_usd, 2) AS sla_penalty_claimed_usd,
    ROUND(unrecovered_penalty_usd, 2) AS unrecovered_penalty_usd,
    ROUND(excess_ss_carrying_usd, 2) AS excess_ss_carrying_usd,
    ROUND(total_leakage_usd, 2) AS total_leakage_usd,
    ROUND((total_leakage_usd * 100.0) / NULLIF(total_spend_usd, 0), 2) AS leakage_pct_of_spend,
    CASE
        WHEN otif_rate < 0.45 OR total_leakage_usd > 120000 THEN 'Critical'
        WHEN otif_rate < 0.65 OR total_leakage_usd > 60000 THEN 'Watchlist'
        ELSE 'Healthy'
    END AS risk_tier
FROM supplier_agg
ORDER BY total_leakage_usd DESC;


DROP VIEW IF EXISTS vw_monthly_leakage_trend;
CREATE VIEW vw_monthly_leakage_trend AS
WITH base_monthly AS (
    SELECT
        SUBSTR(order_date, 1, 7) AS order_month,
        is_otif,
        delay_days,
        expedite_freight_usd,
        stockout_margin_loss_usd,
        unrecovered_penalty_usd,
        total_leakage_usd,
        po_value_usd
    FROM fact_purchase_orders
),
monthly_agg AS (
    SELECT
        order_month,
        COUNT(*) AS total_pos,
        ROUND(AVG(is_otif) * 100.0, 2) AS otif_pct,
        ROUND(AVG(delay_days), 2) AS avg_delay_days,
        ROUND(SUM(expedite_freight_usd), 2) AS expedite_freight_usd,
        ROUND(SUM(stockout_margin_loss_usd), 2) AS stockout_margin_loss_usd,
        ROUND(SUM(unrecovered_penalty_usd), 2) AS unrecovered_penalty_usd,
        ROUND(SUM(total_leakage_usd), 2) AS total_leakage_usd,
        ROUND(SUM(po_value_usd), 2) AS total_spend_usd
    FROM base_monthly
    GROUP BY order_month
)
SELECT
    order_month,
    total_pos,
    otif_pct,
    avg_delay_days,
    expedite_freight_usd,
    stockout_margin_loss_usd,
    unrecovered_penalty_usd,
    total_leakage_usd,
    total_spend_usd,
    ROUND(SUM(total_leakage_usd) OVER (ORDER BY order_month), 2) AS cumulative_leakage_usd
FROM monthly_agg
ORDER BY order_month;


DROP VIEW IF EXISTS vw_lane_risk_report;
CREATE VIEW vw_lane_risk_report AS
WITH base_lane AS (
    SELECT
        s.region AS supplier_region,
        w.warehouse_id,
        w.warehouse_name,
        p.delay_days,
        p.is_otif,
        p.total_leakage_usd,
        p.po_value_usd
    FROM fact_purchase_orders p
    LEFT JOIN dim_suppliers s ON p.supplier_id = s.supplier_id
    LEFT JOIN dim_warehouses w ON p.warehouse_id = w.warehouse_id
),
lane_agg AS (
    SELECT
        supplier_region,
        warehouse_id,
        warehouse_name,
        COUNT(*) AS total_pos,
        ROUND(AVG(delay_days), 2) AS avg_delay_days,
        ROUND(AVG(is_otif) * 100.0, 2) AS otif_pct,
        ROUND(SUM(total_leakage_usd), 2) AS total_leakage_usd,
        ROUND(SUM(po_value_usd), 2) AS total_spend_usd
    FROM base_lane
    GROUP BY supplier_region, warehouse_id, warehouse_name
)
SELECT
    supplier_region,
    warehouse_id,
    warehouse_name,
    total_pos,
    avg_delay_days,
    otif_pct,
    total_leakage_usd,
    total_spend_usd,
    ROUND((total_leakage_usd * 100.0) / NULLIF(total_spend_usd, 0), 2) AS leakage_pct_of_spend
FROM lane_agg
ORDER BY total_leakage_usd DESC;
