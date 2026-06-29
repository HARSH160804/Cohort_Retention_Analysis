"""
data_loader.py
==============
Step 1 of the cohort retention pipeline.

Reads the raw Olist e-commerce CSVs, joins orders to customers, applies a set of
cleaning rules tuned for cohort analysis, and persists a tidy `orders` table to a
local SQLite database that the downstream steps read from.

Run standalone:
    python data_loader.py
"""

import os
import sqlite3

import pandas as pd

# Resolve all paths relative to this file so the script runs from any working dir.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(BASE_DIR, "olist.db")

ORDERS_CSV = os.path.join(DATA_DIR, "olist_orders_dataset.csv")
CUSTOMERS_CSV = os.path.join(DATA_DIR, "olist_customers_dataset.csv")


def load_raw():
    """Read the two raw Olist CSVs from the local data/ folder."""
    if not os.path.exists(ORDERS_CSV) or not os.path.exists(CUSTOMERS_CSV):
        raise FileNotFoundError(
            "Expected both CSVs in the data/ folder:\n"
            f"  {ORDERS_CSV}\n"
            f"  {CUSTOMERS_CSV}\n"
            "Download them from the Olist dataset on Kaggle and place them there."
        )

    orders = pd.read_csv(ORDERS_CSV)
    customers = pd.read_csv(CUSTOMERS_CSV)
    return orders, customers


def clean(orders, customers):
    """Apply cohort-ready cleaning rules and return the tidy dataframe.

    Cleaning decisions (the "why" lives here):
      1. Merge orders -> customers on `customer_id`. In Olist `customer_id` is a
         per-order key; `customer_unique_id` is the true person. We need the
         unique id to track repeat purchases across orders.
      2. Parse `order_purchase_timestamp` to datetime so we can derive months.
      3. Keep only delivered orders. Cancelled / unavailable orders never became
         real revenue, so counting them would inflate retention.
      4. Drop rows missing `customer_unique_id` or the purchase timestamp — a
         cohort can't be assigned without either.
      5. De-duplicate to one order per customer per calendar month (keep first).
         Cohort retention asks "did the customer come back in month N?", a yes/no
         per month, so multiple orders in the same month must not double-count.
    """
    # 1. Merge on the per-order customer_id to attach customer_unique_id.
    df = orders.merge(customers, on="customer_id", how="inner")

    # 2. Parse the purchase timestamp.
    df["order_purchase_timestamp"] = pd.to_datetime(
        df["order_purchase_timestamp"], errors="coerce"
    )

    # 3. Delivered orders only.
    df = df[df["order_status"] == "delivered"].copy()

    # 4. Drop nulls in the fields a cohort depends on.
    df = df.dropna(subset=["customer_unique_id", "order_purchase_timestamp"])

    # 5. One order per customer per month (keep first chronologically).
    df = df.sort_values("order_purchase_timestamp")
    df["order_month"] = df["order_purchase_timestamp"].dt.to_period("M").astype(str)
    df = df.drop_duplicates(subset=["customer_unique_id", "order_month"], keep="first")

    # Keep a focused set of columns for the warehouse table.
    keep = [
        "order_id",
        "customer_id",
        "customer_unique_id",
        "order_status",
        "order_purchase_timestamp",
        "order_month",
        "customer_city",
        "customer_state",
    ]
    keep = [c for c in keep if c in df.columns]
    df = df[keep].reset_index(drop=True)

    # Store timestamp as ISO text so SQLite strftime() works downstream.
    df["order_purchase_timestamp"] = df["order_purchase_timestamp"].dt.strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    return df


def save_to_sqlite(df, db_path=DB_PATH):
    """Persist the cleaned dataframe to SQLite as the `orders` table."""
    with sqlite3.connect(db_path) as conn:
        df.to_sql("orders", conn, if_exists="replace", index=False)
    return db_path


def main():
    print("=" * 60)
    print("STEP 1 — DATA LOADING & CLEANING")
    print("=" * 60)

    orders, customers = load_raw()
    print(f"Raw orders:    {orders.shape[0]:,} rows")
    print(f"Raw customers: {customers.shape[0]:,} rows")

    df = clean(orders, customers)
    print(f"\nCleaned orders table: {df.shape[0]:,} rows x {df.shape[1]} cols")
    print(f"Unique customers:     {df['customer_unique_id'].nunique():,}")
    print(f"Date range:           {df['order_month'].min()} -> {df['order_month'].max()}")

    print("\nSample after cleaning:")
    print(df.head().to_string(index=False))

    path = save_to_sqlite(df)
    print(f"\nSaved cleaned data to SQLite -> {path} (table: orders)")
    return df


if __name__ == "__main__":
    main()
