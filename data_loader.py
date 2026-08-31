"""
data_loader.py
==============
Step 1 of the Cohort Retention Pipeline: Data Ingestion, Cleaning & Data Warehouse Loading.

Business & Technical Objectives:
1. Reads raw Kaggle Olist Brazilian E-Commerce dataset files (`orders` and `customers`).
2. Solves a key data nuance: Olist creates a new `customer_id` for every purchase.
   To track repeat retention, we must join `customer_id` -> `customer_unique_id` (the actual user identity).
3. Applies strict business data cleaning:
   - Keep ONLY 'delivered' orders (cancelled or unfulfilled orders represent zero revenue and distort churn).
   - Collapse multiple purchases by the same customer in the same calendar month into a single activity signal.
4. Stores the cleansed dataset into a local SQLite database (`olist.db`) as the source of truth for downstream SQL analytics.

Run standalone:
    python data_loader.py
"""

import os        # Provides operating system navigation and file path utilities
import sqlite3   # Embedded SQL database engine for local data storage

import pandas as pd  # Data manipulation and tabular analysis library

# Dynamic path resolution: Ensures paths resolve correctly regardless of the directory from which the script is launched.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # Absolute path to the current directory
DATA_DIR = os.path.join(BASE_DIR, "data")               # Folder where raw CSV files live
DB_PATH = os.path.join(BASE_DIR, "olist.db")            # Target SQLite database file path

# Absolute paths to raw input CSV files
ORDERS_CSV = os.path.join(DATA_DIR, "olist_orders_dataset.csv")
CUSTOMERS_CSV = os.path.join(DATA_DIR, "olist_customers_dataset.csv")


def load_raw():
    """
    Reads the two raw CSV datasets from the data/ directory.
    
    Returns:
        tuple: (orders DataFrame, customers DataFrame)
    
    Raises:
        FileNotFoundError: If raw CSV files are missing from the data/ folder.
    """
    # Check if raw files exist before attempting to read
    if not os.path.exists(ORDERS_CSV) or not os.path.exists(CUSTOMERS_CSV):
        raise FileNotFoundError(
            "Expected both CSVs in the data/ folder:\n"
            f"  {ORDERS_CSV}\n"
            f"  {CUSTOMERS_CSV}\n"
            "Download them from the Olist dataset on Kaggle and place them there."
        )

    # Load raw CSVs into memory using Pandas
    orders = pd.read_csv(ORDERS_CSV)
    customers = pd.read_csv(CUSTOMERS_CSV)
    return orders, customers


def clean(orders, customers):
    """
    Applies cohort-ready cleaning rules and returns a standardized Pandas DataFrame.

    Step-by-step cleaning rationale:
      1. Merge `orders` and `customers` on `customer_id`.
         - In the Olist dataset, `customer_id` is a transient key generated PER ORDER.
         - `customer_unique_id` represents the actual human/account.
         - Joining allows us to link multiple orders back to the same real person.
      2. Convert purchase timestamps from strings into native pandas Datetime objects.
      3. Filter for `order_status == 'delivered'`.
         - Incomplete, refunded, or cancelled orders did not result in retained customers.
      4. Drop records with missing customer IDs or purchase timestamps (cannot build cohorts without these).
      5. Deduplicate to one order per customer per calendar month.
         - Cohort retention asks: "Did customer X return in Month N? (Yes/No)".
         - Placing 3 orders in Month 1 counts as 1 retention event for Month 1, avoiding skewed ratios.
      6. Format purchase timestamp as ISO string for native SQLite `strftime()` compatibility downstream.
    """
    # 1. Inner join to attach true person ID (customer_unique_id) to each order
    df = orders.merge(customers, on="customer_id", how="inner")

    # 2. Parse string timestamps into datetime objects (invalid dates become NaT via coerce)
    df["order_purchase_timestamp"] = pd.to_datetime(
        df["order_purchase_timestamp"], errors="coerce"
    )

    # 3. Filter out non-delivered orders (e.g. 'canceled', 'unavailable', 'invoiced')
    df = df[df["order_status"] == "delivered"].copy()

    # 4. Remove missing essential keys
    df = df.dropna(subset=["customer_unique_id", "order_purchase_timestamp"])

    # 5. Sort chronologically by purchase timestamp
    df = df.sort_values("order_purchase_timestamp")
    
    # Extract the calendar month formatted as 'YYYY-MM'
    df["order_month"] = df["order_purchase_timestamp"].dt.to_period("M").astype(str)
    
    # Deduplicate: Keep only the first order placed by a customer in any given calendar month
    df = df.drop_duplicates(subset=["customer_unique_id", "order_month"], keep="first")

    # Filter columns to only what is needed for downstream analysis and data warehousing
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
    # Retain only matching columns that exist in the dataframe
    keep = [c for c in keep if c in df.columns]
    df = df[keep].reset_index(drop=True)

    # Convert timestamp back to standard ISO string ('YYYY-MM-DD HH:MM:SS') for SQLite queries
    df["order_purchase_timestamp"] = df["order_purchase_timestamp"].dt.strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    return df


def save_to_sqlite(df, db_path=DB_PATH):
    """
    Persists the cleaned DataFrame to an SQLite database file.
    
    Args:
        df (DataFrame): Cleansed orders dataframe.
        db_path (str): Path to SQLite database file.
    """
    # Open SQLite connection context manager (automatically manages transaction commit/close)
    with sqlite3.connect(db_path) as conn:
        # Write DataFrame as a SQL table named 'orders' (overwrites if table exists)
        df.to_sql("orders", conn, if_exists="replace", index=False)
    return db_path


def main():
    """
    Main driver function for Data Loading & Cleaning pipeline stage.
    """
    print("=" * 60)
    print("STEP 1 — DATA LOADING & CLEANING")
    print("=" * 60)

    # 1. Load raw data
    orders, customers = load_raw()
    print(f"Raw orders:    {orders.shape[0]:,} rows")
    print(f"Raw customers: {customers.shape[0]:,} rows")

    # 2. Clean data
    df = clean(orders, customers)
    print(f"\nCleaned orders table: {df.shape[0]:,} rows x {df.shape[1]} cols")
    print(f"Unique customers:     {df['customer_unique_id'].nunique():,}")
    print(f"Date range:           {df['order_month'].min()} -> {df['order_month'].max()}")

    print("\nSample after cleaning:")
    print(df.head().to_string(index=False))

    # 3. Save to SQLite database
    path = save_to_sqlite(df)
    print(f"\nSaved cleaned data to SQLite -> {path} (table: orders)")
    return df


# Execute step 1 if run directly from CLI
if __name__ == "__main__":
    main()

