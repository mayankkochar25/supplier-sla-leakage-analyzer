"""
03_export_dashboard_data.py
Queries the SQLite 3-CTE reporting views and writes a compact, static JSON
file to `site/data/dashboard.json` for relative-path loading on GitHub Pages.
"""
from pathlib import Path
import json
import sqlite3
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "warehouse.db"
OUT_PATH = BASE_DIR / "site" / "data" / "dashboard.json"
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)


def main() -> None:
    conn = sqlite3.connect(DB_PATH)

    kpis_df = pd.read_sql_query(
        """
        SELECT
            COUNT(*) AS total_pos,
            ROUND(SUM(po_value_usd), 2) AS total_spend_usd,
            ROUND(AVG(is_otif) * 100.0, 2) AS otif_pct,
            ROUND(AVG(delay_days), 2) AS avg_delay_days,
            ROUND(SUM(qty_defective) * 100.0 / NULLIF(SUM(qty_ordered), 0), 2) AS defect_pct,
            ROUND(SUM(expedite_freight_usd), 2) AS expedite_freight_usd,
            ROUND(SUM(stockout_margin_loss_usd), 2) AS stockout_margin_loss_usd,
            ROUND(SUM(sla_penalty_owed_usd), 2) AS sla_penalty_owed_usd,
            ROUND(SUM(sla_penalty_claimed_usd), 2) AS sla_penalty_claimed_usd,
            ROUND(SUM(unrecovered_penalty_usd), 2) AS unrecovered_penalty_usd,
            ROUND(SUM(excess_ss_carrying_usd), 2) AS excess_ss_carrying_usd,
            ROUND(SUM(total_leakage_usd), 2) AS total_leakage_usd
        FROM fact_purchase_orders
        """,
        conn,
    )
    suppliers = pd.read_sql_query("SELECT * FROM vw_supplier_sla_report", conn).to_dict(orient="records")
    monthly = pd.read_sql_query("SELECT * FROM vw_monthly_leakage_trend", conn).to_dict(orient="records")
    lanes = pd.read_sql_query("SELECT * FROM vw_lane_risk_report", conn).to_dict(orient="records")

    defects = pd.read_sql_query(
        """
        SELECT defect_reason, SUM(qty_defective) AS defective_units, COUNT(*) AS affected_pos
        FROM fact_purchase_orders
        WHERE qty_defective > 0
        GROUP BY defect_reason
        ORDER BY defective_units DESC
        """,
        conn,
    ).to_dict(orient="records")

    conn.close()

    k = kpis_df.iloc[0].to_dict()
    k["claim_recovery_pct"] = round(
        (k["sla_penalty_claimed_usd"] / k["sla_penalty_owed_usd"] * 100.0) if k["sla_penalty_owed_usd"] else 0.0, 1
    )
    k["leakage_pct_of_spend"] = round(
        (k["total_leakage_usd"] / k["total_spend_usd"] * 100.0) if k["total_spend_usd"] else 0.0, 2
    )

    payload = {
        "meta": {
            "project": "Supplier SLA Penalty & Working-Capital Leakage Analyzer",
            "dataset_type": "SYNTHETIC",
            "random_seed": 42,
            "period": "Jan 2025 – Dec 2025",
            "note": "All records are synthetically generated with a fixed seed (42) for portfolio demonstration.",
        },
        "kpis": k,
        "suppliers": suppliers,
        "monthly": monthly,
        "lanes": lanes,
        "defects": defects,
    }

    OUT_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Exported {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
