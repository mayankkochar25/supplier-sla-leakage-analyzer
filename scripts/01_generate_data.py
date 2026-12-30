"""
01_generate_data.py
Generates a realistic, reproducible SYNTHETIC dataset for the
Supplier SLA Penalty & Working-Capital Leakage Analyzer.

Fixed random seed: 42
Dataset label: SYNTHETIC (for portfolio/educational demonstration only).
"""
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)


def build_suppliers() -> pd.DataFrame:
    suppliers = [
        ("SUP-01", "Apex Industrial Components", "International", "APAC", 18, 0.035, 0.92, 0.012, 1.35, 4.2),
        ("SUP-02", "Meridian Fasteners Ltd", "Domestic", "Midwest", 6, 0.020, 0.95, 0.008, 0.95, 1.8),
        ("SUP-03", "Nordic Precision GmbH", "International", "EMEA", 14, 0.030, 0.94, 0.007, 1.15, 2.5),
        ("SUP-04", "Pacific Rim Plastics", "International", "APAC", 21, 0.040, 0.90, 0.025, 1.60, 6.8),
        ("SUP-05", "Heartland Packaging Co", "Domestic", "South", 5, 0.015, 0.96, 0.005, 0.80, 1.1),
        ("SUP-06", "Delta Electronics Corp", "International", "APAC", 16, 0.045, 0.92, 0.028, 1.55, 7.2),
        ("SUP-07", "Summit Alloy Works", "Domestic", "Northeast", 7, 0.025, 0.94, 0.010, 1.00, 2.0),
        ("SUP-08", "Veridian Coatings Inc", "Regional", "West", 8, 0.020, 0.93, 0.014, 1.10, 2.9),
        ("SUP-09", "Iberia Valve Systems", "International", "EMEA", 15, 0.035, 0.91, 0.019, 1.40, 4.6),
        ("SUP-10", "Great Lakes Hydraulics", "Domestic", "Midwest", 6, 0.020, 0.95, 0.009, 0.90, 1.5),
        ("SUP-11", "Cascade Thermal Supply", "Regional", "West", 9, 0.025, 0.92, 0.016, 1.25, 3.4),
        ("SUP-12", "Vanguard Cable & Wire", "Domestic", "South", 5, 0.018, 0.95, 0.006, 0.85, 1.3),
        ("SUP-13", "Southern Cross Motors", "International", "APAC", 20, 0.050, 0.90, 0.031, 1.75, 8.1),
        ("SUP-14", "Keystone Rubber Goods", "Domestic", "Northeast", 7, 0.022, 0.94, 0.011, 1.05, 2.2),
    ]
    return pd.DataFrame(
        suppliers,
        columns=[
            "supplier_id",
            "supplier_name",
            "supplier_tier",
            "region",
            "promised_lead_days",
            "sla_penalty_pct_per_week",
            "target_otif",
            "base_defect_rate",
            "delay_mean_days",
            "delay_std_days",
        ],
    )


def build_warehouses() -> pd.DataFrame:
    rows = [
        ("WH-E", "Newark East DC", "Northeast", 0.24),
        ("WH-M", "Chicago Midwest DC", "Midwest", 0.22),
        ("WH-S", "Dallas South DC", "South", 0.21),
        ("WH-W", "Reno West DC", "West", 0.23),
    ]
    return pd.DataFrame(
        rows,
        columns=["warehouse_id", "warehouse_name", "region", "annual_carrying_cost_rate"],
    )


def build_skus() -> pd.DataFrame:
    categories = [
        ("Fasteners", 8.5, 0.34),
        ("Electronics", 68.0, 0.42),
        ("Hydraulics", 44.0, 0.38),
        ("Packaging", 4.2, 0.28),
        ("Motors & Valves", 95.0, 0.44),
        ("Plastics & Rubber", 16.5, 0.31),
    ]
    rows = []
    for i in range(1, 121):
        cat, base_cost, margin = categories[(i - 1) % len(categories)]
        unit_cost = round(float(base_cost * rng.uniform(0.75, 1.35)), 2)
        gross_margin_pct = round(float(np.clip(margin + rng.normal(0, 0.04), 0.18, 0.55)), 3)
        abc = "A" if i <= 24 else ("B" if i <= 66 else "C")
        rows.append((f"SKU-{i:03d}", cat, unit_cost, gross_margin_pct, abc))
    return pd.DataFrame(
        rows,
        columns=["sku_id", "category", "unit_cost", "gross_margin_pct", "abc_class"],
    )


def build_purchase_orders(suppliers: pd.DataFrame, warehouses: pd.DataFrame, skus: pd.DataFrame) -> pd.DataFrame:
    n_pos = 8400
    start_date = np.datetime64("2025-01-01")
    end_date = np.datetime64("2025-12-31")
    total_days = int((end_date - start_date) / np.timedelta64(1, "D"))

    # Slight volume skew toward key suppliers
    sup_weights = np.array([1.1, 1.0, 0.9, 1.3, 1.1, 1.25, 0.85, 0.9, 0.95, 0.85, 0.9, 1.0, 1.15, 0.8])
    sup_weights = sup_weights / sup_weights.sum()

    sup_idx = rng.choice(len(suppliers), size=n_pos, p=sup_weights)
    wh_idx = rng.choice(len(warehouses), size=n_pos, p=[0.28, 0.26, 0.24, 0.22])
    sku_idx = rng.choice(len(skus), size=n_pos)

    order_offsets = rng.integers(0, total_days, size=n_pos)
    order_dates = pd.to_datetime(start_date + order_offsets.astype("timedelta64[D]"))

    records = []
    for i in range(n_pos):
        s = suppliers.iloc[sup_idx[i]]
        w = warehouses.iloc[wh_idx[i]]
        k = skus.iloc[sku_idx[i]]

        o_date = order_dates[i]
        # Seasonal Q3/Q4 congestion bump for international lanes
        month = o_date.month
        season_mult = 1.35 if (s["supplier_tier"] == "International" and month in (9, 10, 11)) else 1.0
        # Slight extra friction on WH-W for APAC lanes
        lane_bump = 2.1 if (s["region"] == "APAC" and w["warehouse_id"] == "WH-W") else 0.0

        promised_days = int(s["promised_lead_days"])
        promised_date = o_date + pd.Timedelta(days=promised_days)

        # Skewed actual delay
        raw_delay = rng.normal(s["delay_mean_days"] * season_mult + lane_bump, s["delay_std_days"])
        # Clamp unrealistic early arrivals
        delay_days = int(np.clip(round(raw_delay), -3, 28))
        actual_lead_days = max(1, promised_days + delay_days)
        actual_date = o_date + pd.Timedelta(days=actual_lead_days)

        # Quantity based on ABC class
        if k["abc_class"] == "A":
            qty_ordered = int(rng.integers(120, 480))
        elif k["abc_class"] == "B":
            qty_ordered = int(rng.integers(60, 260))
        else:
            qty_ordered = int(rng.integers(25, 140))

        # Defect / short-ship
        defect_rate = float(np.clip(rng.normal(s["base_defect_rate"], s["base_defect_rate"] * 0.45), 0.0, 0.14))
        qty_defective = int(round(qty_ordered * defect_rate))
        short_ship = int(rng.binomial(max(1, int(qty_ordered * 0.08)), 0.18 if delay_days > 4 else 0.03))
        qty_received = max(0, qty_ordered - qty_defective - short_ship)

        po_value = round(qty_ordered * float(k["unit_cost"]), 2)
        status = "Delivered"

        # Costs triggered by lateness / defects
        late_days = max(0, delay_days)
        expedite_freight_usd = 0.0
        if late_days >= 4 and rng.random() < (0.48 if k["abc_class"] == "A" else 0.25):
            expedite_freight_usd = round(float(po_value * rng.uniform(0.06, 0.18)), 2)

        stockout_margin_loss_usd = 0.0
        if late_days >= 5 or qty_received < qty_ordered * 0.94:
            missed_units = max(0, qty_ordered - qty_received) + (int(qty_ordered * 0.05) if late_days >= 7 else 0)
            stockout_margin_loss_usd = round(missed_units * float(k["unit_cost"]) * float(k["gross_margin_pct"]), 2)

        # Contracted SLA penalty owed vs actually claimed
        penalty_owed_usd = 0.0
        penalty_claimed_usd = 0.0
        if late_days > 0:
            weeks_late = late_days / 7.0
            penalty_owed_usd = round(po_value * float(s["sla_penalty_pct_per_week"]) * weeks_late, 2)
            # Only ~38% of eligible penalties actually get claimed due to manual AP process
            claim_prob = 0.55 if penalty_owed_usd > 450 else 0.22
            if rng.random() < claim_prob:
                penalty_claimed_usd = round(penalty_owed_usd * float(rng.uniform(0.75, 1.0)), 2)

        # Safety stock carrying cost attributed to delay volatility
        safety_stock_days = max(0.0, float(s["delay_std_days"]) * 0.85)
        excess_ss_cost_usd = round(
            (po_value / 365.0) * safety_stock_days * float(w["annual_carrying_cost_rate"]), 2
        )

        defect_reason = "None"
        if qty_defective > 0:
            defect_reason = str(rng.choice(["Packaging Damage", "Spec Mismatch", "Moisture/Corrosion", "Label Error"], p=[0.42, 0.28, 0.18, 0.12]))

        records.append(
            {
                "po_id": f"PO-{20250000 + i}",
                "order_date": o_date.strftime("%Y-%m-%d"),
                "promised_date": promised_date.strftime("%Y-%m-%d"),
                "actual_delivery_date": actual_date.strftime("%Y-%m-%d"),
                "supplier_id": s["supplier_id"],
                "warehouse_id": w["warehouse_id"],
                "sku_id": k["sku_id"],
                "qty_ordered": qty_ordered,
                "qty_received": qty_received,
                "qty_defective": qty_defective,
                "po_value_usd": po_value,
                "expedite_freight_usd": expedite_freight_usd,
                "stockout_margin_loss_usd": stockout_margin_loss_usd,
                "sla_penalty_owed_usd": penalty_owed_usd,
                "sla_penalty_claimed_usd": penalty_claimed_usd,
                "excess_ss_carrying_usd": excess_ss_cost_usd,
                "defect_reason": defect_reason,
                "status": status,
            }
        )

    df = pd.DataFrame(records)

    # Inject realistic messy edge cases for data-cleaning showcase
    # 1. Open/In-Transit POs with missing actual_delivery_date (NA)
    in_transit_idx = rng.choice(df.index, size=140, replace=False)
    df.loc[in_transit_idx, "actual_delivery_date"] = np.nan
    df.loc[in_transit_idx, "qty_received"] = 0
    df.loc[in_transit_idx, "status"] = "In-Transit"

    # 2. Cancelled POs (NA delivery date)
    remaining_idx = df.index.difference(in_transit_idx)
    cancelled_idx = rng.choice(remaining_idx, size=65, replace=False)
    df.loc[cancelled_idx, "actual_delivery_date"] = np.nan
    df.loc[cancelled_idx, "qty_received"] = 0
    df.loc[cancelled_idx, "status"] = "Cancelled"

    # 3. Missing defect_reason strings
    na_reason_idx = rng.choice(df.index[df["qty_defective"] > 0], size=45, replace=False)
    df.loc[na_reason_idx, "defect_reason"] = np.nan

    # 4. Data-entry negative/impossible delivery date anomaly (actual before order date)
    bad_date_idx = rng.choice(df.index[df["status"] == "Delivered"], size=18, replace=False)
    df.loc[bad_date_idx, "actual_delivery_date"] = (
        pd.to_datetime(df.loc[bad_date_idx, "order_date"]) - pd.Timedelta(days=4)
    ).dt.strftime("%Y-%m-%d")

    # 5. Whitespace in supplier_id / warehouse_id
    ws_idx = rng.choice(df.index, size=50, replace=False)
    df.loc[ws_idx, "supplier_id"] = " " + df.loc[ws_idx, "supplier_id"] + " "

    # 6. Exact duplicate rows (simulating double ERP extract)
    dupes = df.sample(n=42, random_state=SEED)
    df = pd.concat([df, dupes], ignore_index=True)

    return df


def main() -> None:
    suppliers = build_suppliers()
    warehouses = build_warehouses()
    skus = build_skus()
    pos_raw = build_purchase_orders(suppliers, warehouses, skus)

    suppliers.to_csv(RAW_DIR / "suppliers.csv", index=False)
    warehouses.to_csv(RAW_DIR / "warehouses.csv", index=False)
    skus.to_csv(RAW_DIR / "skus.csv", index=False)
    pos_raw.to_csv(RAW_DIR / "purchase_orders_raw.csv", index=False)

    print(f"Generated SYNTHETIC dataset (seed={SEED}):")
    print(f"  suppliers.csv: {len(suppliers)} rows")
    print(f"  warehouses.csv: {len(warehouses)} rows")
    print(f"  skus.csv: {len(skus)} rows")
    print(f"  purchase_orders_raw.csv: {len(pos_raw)} rows (includes seeded messy edge cases)")


if __name__ == "__main__":
    main()
