# Supplier SLA Penalty & Working-Capital Leakage Analyzer

> **Synthetic Dataset Notice:** All records in this repository are **SYNTHETIC**, generated deterministically with `numpy.random.default_rng(42)` in [`scripts/01_generate_data.py`](scripts/01_generate_data.py) for Business Analyst portfolio demonstration.

An end-to-end **Business Analyst** portfolio project that reframes late supplier deliveries as a **financial liability**—quantifying unrecovered SLA penalties, expedite air-freight surcharges, stockout margin loss, and excess safety-stock carrying cost.

## Business Problem & Stakeholders
- **Stakeholders:** VP of Supply Chain (OTIF reliability), Finance Controller (working capital & freight variance), Procurement Lead (vendor SLA enforcement).
- **Goal:** Quantify exact dollar leakage across 14 suppliers, 4 distribution centers, and 120 SKUs (Jan–Dec 2025), surface the highest-risk lanes, and propose an ROI-backed remediation plan.

## Tool Stack
- **Python (`pandas`, `numpy`)** — reproducible synthetic data generation (`seed=42`), profiling, cleaning pipeline, and JSON export.
- **SQL (`SQLite`)** — modular **3-CTE reporting views** (`sql/reporting_views.sql`): `vw_supplier_sla_report`, `vw_monthly_leakage_trend`, `vw_lane_risk_report`.
- **Interactive Static Website (`site/`)** — HTML/CSS/JS dashboard loading `./data/dashboard.json` via relative path (GitHub Pages ready), dark/light mode toggle, interactive Stakeholder Q&A Brief, SVG charts, and filterable supplier risk scorecard.

## Key Insights (Synthetic Dataset, `seed=42`)
- **8,442 raw POs &rarr; 8,177 clean delivered POs** (removed 42 duplicates, 140 in-transit, 65 cancelled, and 18 invalid negative lead-time anomalies; imputed 1,439 missing `defect_reason` entries).
- **OTIF rate:** **26.60%** (against 90%–96% contracted SLA targets).
- **Total Financial Leakage:** **$1,110,020.08** (expedite freight + stockout margin loss + unrecovered SLA penalties).
- **Unrecovered SLA Penalties:** **$414,348.96** left unclaimed due to manual Accounts Payable tracking.
- **Excess Safety-Stock Carrying Cost:** **$100,504.29** tied up in buffer inventory from delay volatility.

## How to Run Locally
```bash
# 1. Regenerate synthetic raw data (seed=42)
python scripts/01_generate_data.py

# 2. Clean, profile, load SQLite DB & apply 3-CTE reporting views
python scripts/02_clean_and_profile.py

# 3. Export static JSON for the dashboard
python scripts/03_export_dashboard_data.py

# 4. Preview the interactive website locally
python -m http.server 8000 --directory site
```

Then open `http://localhost:8000` in your browser.

## Live Site Preview (GitHub Pages)
The `site/` folder uses **relative paths** (`./data/dashboard.json`, `./styles.css`, `./app.js`), so it can be deployed directly to GitHub Pages (Settings &rarr; Pages &rarr; deploy from `main` / `site` folder or root copy).

## Documentation
- [`docs/DATA_PROFILING_LOG.md`](docs/DATA_PROFILING_LOG.md) — full cleaning audit trail and data limits.
- [`docs/FINDINGS_AND_RECOMMENDATIONS.md`](docs/FINDINGS_AND_RECOMMENDATIONS.md) — drivers, outliers, P1–P4 action plan, and impact measurement.
- [`docs/INTERVIEW_PITCH.md`](docs/INTERVIEW_PITCH.md) — concise 30–60 second interview pitch.

## License
Released under the [MIT License](LICENSE).
