# Data Profiling & Cleaning Log

> **Dataset Notice:** All records in this project are **SYNTHETIC** (generated with `numpy.random.default_rng(42)` in [`scripts/01_generate_data.py`](../scripts/01_generate_data.py)) for Business Analyst portfolio demonstration.

## Raw Dataset Snapshot
- `data/raw/suppliers.csv`: **14** supplier master records (tier, region, promised lead days, SLA penalty %/week, target OTIF, defect & delay parameters).
- `data/raw/warehouses.csv`: **4** distribution centers with annual inventory carrying-cost rates (21%–24%).
- `data/raw/skus.csv`: **120** SKUs across 6 product categories with unit cost, gross margin %, and ABC classification.
- `data/raw/purchase_orders_raw.csv`: **8,442** purchase order rows spanning **Jan 2025 – Dec 2025**.

## Cleaning Rules & Audit Trail (`scripts/02_clean_and_profile.py`)
| Step | Issue Detected | Count | Business Rule / Action Taken |
| :--- | :--- | ---: | :--- |
| 1 | Leading/trailing whitespace in IDs (`supplier_id`, `warehouse_id`, etc.) | 50+ | Applied `.str.strip()` before deduplication and joins. |
| 2 | Exact duplicate `po_id` rows (double ERP extract) | **42** | Dropped duplicates keeping first occurrence (`keep="first"`). |
| 3 | `In-Transit` POs with `NA` `actual_delivery_date` | **140** | Excluded from OTIF/SLA denominator (not yet delivered). |
| 4 | `Cancelled` POs with `NA` `actual_delivery_date` | **65** | Excluded from OTIF/SLA denominator (never fulfilled). |
| 5 | Negative lead-time anomalies (`actual_delivery_date < order_date`) | **18** | Removed as ERP data-entry errors; documented for source-system audit. |
| 6 | Missing `defect_reason` values (including `"None"` parsed as `NaN` by pandas) | **1,439** | Imputed with `"Unspecified"` so defect-reason rollups never drop rows. |

## Final Clean Fact Table
- **8,177** clean `Delivered` purchase orders loaded into `data/cleaned/purchase_orders_clean.csv` and SQLite `data/warehouse.db` (`fact_purchase_orders`).
- Engineered metrics: `promised_lead_days`, `actual_lead_days`, `delay_days`, `is_on_time`, `is_in_full`, `is_otif`, `unrecovered_penalty_usd`, and `total_leakage_usd`.

## Data Limits
- Synthetic parameters model realistic seasonality (Q3/Q4 international congestion) and lane friction (APAC → West DC), not audited ERP invoices.
- Excess safety-stock carrying cost is estimated using supplier delay standard deviation × warehouse carrying-cost rate; live finance reconciliation should validate SKU-level reorder points.
