"""
cohort_analysis.py
==================
Step 2 of the Cohort Retention Pipeline: SQL Cohort Construction & Retention Matrix Generation.

Business & Analytical Core:
- Defines customer cohorts by their acquisition month (the calendar month of their first delivered order).
- Uses SQL Common Table Expressions (CTEs) in SQLite to calculate the `cohort_index` offset:
  `cohort_index = (order_year - acquisition_year) * 12 + (order_month - acquisition_month)`
  Index 0 = Acquisition month (100% of customers present).
  Index 1 = 1st month after acquisition... up to Index 11 (1st anniversary).
- Pivots the relational results in Pandas into two standard matrix formats:
    1. cohort_matrix.csv        - Raw headcount of returning unique customers.
    2. cohort_retention_pct.csv - Percentage retention matrix (normalized by Month 0 size).

Run standalone:
    python cohort_analysis.py
"""

import os        # File path operations
import sqlite3   # Database connection to read SQLite tables

import pandas as pd  # Data manipulation and matrix pivoting

# Path configuration relative to current file location
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "olist.db")
MATRIX_CSV = os.path.join(BASE_DIR, "cohort_matrix.csv")
PCT_CSV = os.path.join(BASE_DIR, "cohort_retention_pct.csv")

# Maximum tracking window: 0 (month of first purchase) through 11 (month 12 / 1 year later)
MAX_INDEX = 11

# SQL CTE Query pipeline:
# We perform date arithmetic dynamically in SQL using strftime() to compute calendar-month offsets cleanly.
COHORT_SQL = f"""
WITH first_orders AS (
    -- CTE 1: Identifies the acquisition date (earliest purchase timestamp) for each customer.
    SELECT
        customer_unique_id,
        MIN(order_purchase_timestamp) AS first_order_ts
    FROM orders
    GROUP BY customer_unique_id
),
activity AS (
    -- CTE 2: Joins all customer orders back to their first order timestamp.
    -- Extracts cohort_month (YYYY-MM) and computes cohort_index (whole calendar month offset).
    SELECT
        o.customer_unique_id,
        strftime('%Y-%m', f.first_order_ts)           AS cohort_month,
        strftime('%Y-%m', o.order_purchase_timestamp) AS order_month,
        
        -- Month offset formula: (Year_diff * 12) + Month_diff
        -- E.g., First order in Dec 2017 (2017-12), repeat order in Jan 2018 (2018-01):
        -- (2018 - 2017) * 12 + (1 - 12) = 12 - 11 = 1 (Month 1 retention)
        (CAST(strftime('%Y', o.order_purchase_timestamp) AS INTEGER)
            - CAST(strftime('%Y', f.first_order_ts) AS INTEGER)) * 12
        + (CAST(strftime('%m', o.order_purchase_timestamp) AS INTEGER)
            - CAST(strftime('%m', f.first_order_ts) AS INTEGER)) AS cohort_index
    FROM orders o
    JOIN first_orders f
      ON o.customer_unique_id = f.customer_unique_id
)
-- Deduplicate customer activity so a customer is counted at most once per cohort_index offset
SELECT DISTINCT
    customer_unique_id,
    cohort_month,
    cohort_index
FROM activity
WHERE cohort_index BETWEEN 0 AND {MAX_INDEX}
"""


def load_activity(db_path=DB_PATH):
    """
    Executes the SQL CTE query against the SQLite database and returns customer cohort records.

    Returns:
        DataFrame: Clean activity data containing columns [customer_unique_id, cohort_month, cohort_index].
    """
    # Guard clause: verify database file exists
    if not os.path.exists(db_path):
        raise FileNotFoundError(
            f"{db_path} not found. Run data_loader.py first to build the orders table."
        )
    # Execute query using pandas read_sql_query
    with sqlite3.connect(db_path) as conn:
        activity = pd.read_sql_query(COHORT_SQL, conn)
    return activity


def build_matrices(activity):
    """
    Transforms per-customer cohort records into aggregate raw count and percentage matrices.

    Args:
        activity (DataFrame): Output from load_activity().

    Returns:
        tuple: (raw headcount matrix DataFrame, retention percentage matrix DataFrame)
    """
    # 1. Aggregate unique customers grouped by acquisition month and cohort index offset
    counts = (
        activity.groupby(["cohort_month", "cohort_index"])["customer_unique_id"]
        .nunique()
        .reset_index(name="n_customers")
    )

    # 2. Pivot the aggregated table: Rows = Acquisition Cohort, Columns = Month Index (0..11)
    matrix = counts.pivot(
        index="cohort_month", columns="cohort_index", values="n_customers"
    )
    matrix = matrix.sort_index()  # Ensure chronological order of cohorts

    # 3. Calculate retention percentages:
    # Divide every value in each row by the starting cohort size (Column 0), then multiply by 100
    cohort_sizes = matrix[0]
    pct = matrix.divide(cohort_sizes, axis=0) * 100
    pct = pct.round(2)  # Round to 2 decimal places for clean formatting

    return matrix, pct


def main():
    """
    Main driver function for Cohort Construction & Matrix Generation stage.
    """
    print("=" * 60)
    print("STEP 2 — COHORT CONSTRUCTION & RETENTION MATRIX")
    print("=" * 60)

    # 1. Run SQL logic
    activity = load_activity()
    print(f"Cohort activity rows: {activity.shape[0]:,}")
    print(f"Distinct cohorts:     {activity['cohort_month'].nunique()}")

    # 2. Pivot into matrices
    matrix, pct = build_matrices(activity)

    # 3. Export CSV artifacts to disk
    matrix.to_csv(MATRIX_CSV)
    pct.to_csv(PCT_CSV)

    print(f"\nRaw cohort matrix ({matrix.shape[0]} cohorts x {matrix.shape[1]} months):")
    print(matrix.head().to_string())
    print(f"\nRetention % matrix (first rows):")
    print(pct.head().to_string())

    print(f"\nSaved raw matrix      -> {MATRIX_CSV}")
    print(f"Saved retention %     -> {PCT_CSV}")
    return matrix, pct


# Run directly if script is executed from command line
if __name__ == "__main__":
    main()

