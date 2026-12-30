"""
02_clean_and_profile.py
Profiles, cleans, documents every edge case, and loads the cleaned tables
into a local SQLite database (`data/warehouse.db`), then applies modular
3-CTE reporting views from `sql/reporting_views.sql`.
"""
from pathlib import Path
import sqlite3
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "cleaned"
CLEAN_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = BASE_DIR / "data" / "warehouse.db"
SQL_VIEWS_PATH = BASE_DIR / "sql" / "reporting_views.sql"


def main() -> None:
    suppliers = pd.read_csv(RAW_DIR / "suppliers.csv")
    warehouses = pd.read_csv(RAW_DIR / "warehouses.csv")
    skus = pd.read_csv(RAW_DIR / "skus.csv")
    raw = pd.read_csv(RAW_DIR / "purchase_orders_raw.csv")

    raw_rows = len(raw)

    # 1. Trim whitespace on key text fields
    for col in ["po_id", "supplier_id", "warehouse_id", "sku_id", "status"]:
        raw[col] = raw[col].astype(str).str.strip()

    # 2. Drop exact duplicate POs
    dupes_removed = int(raw.duplicated(subset=["po_id"]).sum())
    df = raw.drop_duplicates(subset=["po_id"], keep="first").copy()

    # 3. Parse dates cleanly
    for col in ["order_date", "promised_date", "actual_delivery_date"]:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    # 4. Separate non-delivered records (business rule: exclude from OTIF/SLA denominator)
    in_transit_count = int((df["status"] == "In-Transit").sum())
    cancelled_count = int((df["status"] == "Cancelled").sum())
    df = df[df["status"] == "Delivered"].copy()

    # 5. Remove impossible negative lead-time anomalies (actual_delivery_date < order_date)
    invalid_date_mask = df["actual_delivery_date"] < df["order_date"]
    invalid_dates_removed = int(invalid_date_mask.sum())
    df = df[~invalid_date_mask].copy()

    # 6. Impute missing defect_reason where qty_defective > 0 as 'Unspecified'
    na_defect_reason_imputed = int(df["defect_reason"].isna().sum())
    df["defect_reason"] = df["defect_reason"].fillna("Unspecified")

    # 7. Engineer analytical fields
    df["promised_lead_days"] = (df["promised_date"] - df["order_date"]).dt.days
    df["actual_lead_days"] = (df["actual_delivery_date"] - df["order_date"]).dt.days
    df["delay_days"] = (df["actual_delivery_date"] - df["promised_date"]).dt.days
    df["is_on_time"] = (df["delay_days"] <= 0).astype(int)
    df["is_in_full"] = (df["qty_received"] >= df["qty_ordered"] * 0.98).astype(int)
    df["is_otif"] = ((df["is_on_time"] == 1) & (df["is_in_full"] == 1)).astype(int)
    df["unrecovered_penalty_usd"] = (df["sla_penalty_owed_usd"] - df["sla_penalty_claimed_usd"]).clip(lower=0).round(2)
    df["total_leakage_usd"] = (
        df["expedite_freight_usd"]
        + df["stockout_margin_loss_usd"]
        + df["unrecovered_penalty_usd"]
    ).round(2)

    # Store ISO date strings for SQLite friendliness
    for col in ["order_date", "promised_date", "actual_delivery_date"]:
        df[col] = df[col].dt.strftime("%Y-%m-%d")

    df.to_csv(CLEAN_DIR / "purchase_orders_clean.csv", index=False)

    # Load into SQLite
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    suppliers.to_sql("dim_suppliers", conn, index=False, if_exists="replace")
    warehouses.to_sql("dim_warehouses", conn, index=False, if_exists="replace")
    skus.to_sql("dim_skus", conn, index=False, if_exists="replace")
    df.to_sql("fact_purchase_orders", conn, index=False, if_exists="replace")

    if SQL_VIEWS_PATH.exists():
        conn.executescript(SQL_VIEWS_PATH.read_text(encoding="utf-8"))

    conn.commit()
    conn.close()

    print("Cleaning & Profiling Summary:")
    print(f"  Raw rows:                    {raw_rows}")
    print(f"  Duplicates removed:          {dupes_removed}")
    print(f"  In-Transit excluded (NA):    {in_transit_count}")
    print(f"  Cancelled excluded (NA):     {cancelled_count}")
    print(f"  Invalid date rows removed:   {invalid_dates_removed}")
    print(f"  Missing defect_reason fixed: {na_defect_reason_imputed}")
    print(f"  Final clean Delivered POs:   {len(df)}")
    print(f"  OTIF rate:                   {df['is_otif'].mean()*100:.2f}%")
    print(f"  Total Financial Leakage:     ${df['total_leakage_usd'].sum():,.2f}")
    print(f"  Unrecovered SLA Penalties:   ${df['unrecovered_penalty_usd'].sum():,.2f}")
    print(f"  Excess SS Carrying Cost:     ${df['excess_ss_carrying_usd'].sum():,.2f}")


if __name__ == "__main__":
    main()
