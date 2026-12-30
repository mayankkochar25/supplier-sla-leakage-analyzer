# Findings, Outliers & Recommendations

> **Dataset Notice:** All metrics are derived from the reproducible **SYNTHETIC** dataset (`seed=42`, 8,177 clean delivered POs, Jan 2025 – Dec 2025).

## Executive Summary
Despite steady purchase order volume across 14 suppliers and 4 distribution centers, **overall OTIF sits at 26.60%** (far below the 90–96% contracted SLA targets). The business absorbed **$1,110,020.08 in total financial leakage** plus **$100,504.29 in excess safety-stock carrying cost** tied up due to supplier delay volatility.

## Leakage Breakdown
1. **Unrecovered SLA Penalties — `$414,348.96` (37.3% of leakage):** Contracted late-delivery credits are owed automatically under vendor agreements, but manual Accounts Payable tracking leaves the majority unclaimed.
2. **Stockout Margin Loss & Expedite Freight — `$695,671.12` (62.7% of leakage):** Late or short-shipped deliveries on A-class SKUs trigger emergency air-freight surcharges and lost gross margin.
3. **Excess Safety-Stock Carrying Cost — `$100,504.29`:** Cash tied up in buffer inventory held purely to absorb erratic international lead times.

## Key Drivers & Outliers
- **International APAC lanes drive disproportionate leakage:** Suppliers with 16–21 day promised lead times and high delay variance (`SUP-04`, `SUP-06`, `SUP-13`) exhibit the worst OTIF and highest per-PO leakage.
- **Seasonal Q3/Q4 congestion spike:** International lanes experience elevated delays during Sept–Nov, pushing cumulative leakage sharply upward heading into peak season.
- **Manual SLA claim gap:** Smaller penalties (< `$450`) are frequently ignored by AP, creating steady "death by a thousand cuts" margin erosion.

## Concrete Recommendations
| Priority | Action | Owner | Target KPI & Impact |
| :--- | :--- | :--- | :--- |
| **P1** | **Automate SLA Penalty Deduction at Invoice Match** | Finance / AP | Recover **80%+** of eligible late-delivery credits (~**\$250K–\$330K/yr** reclaimed without renegotiating contracts). |
| **P2** | **Quarterly Scorecard & Dual-Sourcing for Critical Suppliers** | Procurement | Shift 20–30% of volume on highest-variance A-class SKUs to domestic/regional backups to cut expedite freight by **25–35%**. |
| **P3** | **Pre-Season Buffer & Lane Re-Routing (APAC → West DC)** | Supply Chain Ops | Pull Q3/Q4 international orders forward by 7–10 days ahead of Sept congestion to stabilize OTIF. |
| **P4** | **Standardize Defect Reason Capture in Receiving ERP** | Warehouse Ops | Make `defect_reason` mandatory on short-ships/rejects so quality claims have clean audit evidence. |

## Post-Change Impact Measurement Plan
- **30 days:** Audit `% of eligible SLA credits claimed` weekly (baseline vs. target ≥80%).
- **60–90 days:** Track `expedite freight as % of PO spend` and `delay_days` on reallocated A-class SKUs.
- **Quarterly:** Re-run `scripts/02_clean_and_profile.py` and `sql/reporting_views.sql` to compare supplier risk-tier migration (`Critical` → `Watchlist` → `Healthy`).
