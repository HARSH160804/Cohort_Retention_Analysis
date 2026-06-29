"""
cohort_analysis.py
==================
Step 2 of the pipeline.

Reads the cleaned `orders` table from SQLite, builds each customer's cohort using
SQL common-table-expressions (CTEs), then pivots a monthly retention matrix in
Pandas. Two artefacts are written:

    cohort_matrix.csv        - raw count of returning customers per cohort/index
    cohort_retention_pct.csv - the same matrix normalised to a % of cohort size

Run standalone (requires data_loader.py to have built olist.db first):
    python cohort_analysis.py
"""

import os
import sqlite3

import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "olist.db")
MATRIX_CSV = os.path.join(BASE_DIR, "cohort_matrix.csv")
PCT_CSV = os.path.join(BASE_DIR, "cohort_retention_pct.csv")

# Cohort window: month 0 (acquisition) through month 11 (first anniversary).
MAX_INDEX = 11

# SQL CTE pipeline. Everything date-related is derived from the data — no
# hardcoded ranges. strftime() lets SQLite work in whole calendar months so the
# cohort_index comes out as an integer number of months, never days.
COHORT_SQL = f"""
WITH first_orders AS (
    -- Each customer's acquisition timestamp (their very first delivered order).
    SELECT
        customer_unique_id,
        MIN(order_purchase_timestamp) AS first_order_ts
    FROM orders
    GROUP BY customer_unique_id
),
activity AS (
    -- Every order, tagged with the customer's cohort and the order's month.
    SELECT
        o.customer_unique_id,
        strftime('%Y-%m', f.first_order_ts)        AS cohort_month,
        strftime('%Y-%m', o.order_purchase_timestamp) AS order_month,
        -- Whole-month gap between the order and the customer's first order.
        (CAST(strftime('%Y', o.order_purchase_timestamp) AS INTEGER)
            - CAST(strftime('%Y', f.first_order_ts) AS INTEGER)) * 12
        + (CAST(strftime('%m', o.order_purchase_timestamp) AS INTEGER)
            - CAST(strftime('%m', f.first_order_ts) AS INTEGER)) AS cohort_index
    FROM orders o
    JOIN first_orders f
      ON o.customer_unique_id = f.customer_unique_id
)
-- One row per (customer, cohort, month-offset) so the pivot counts each
-- customer at most once per cohort_index.
SELECT DISTINCT
    customer_unique_id,
    cohort_month,
    cohort_index
FROM activity
WHERE cohort_index BETWEEN 0 AND {MAX_INDEX}
"""


def load_activity(db_path=DB_PATH):
    """Run the CTE query and return the per-customer cohort activity frame."""
    if not os.path.exists(db_path):
        raise FileNotFoundError(
            f"{db_path} not found. Run data_loader.py first to build the orders table."
        )
    with sqlite3.connect(db_path) as conn:
        activity = pd.read_sql_query(COHORT_SQL, conn)
    return activity


def build_matrices(activity):
    """Pivot the activity frame into a raw count matrix and a % retention matrix."""
    # Count distinct customers in each (cohort_month, cohort_index) bucket.
    counts = (
        activity.groupby(["cohort_month", "cohort_index"])["customer_unique_id"]
        .nunique()
        .reset_index(name="n_customers")
    )

    matrix = counts.pivot(
        index="cohort_month", columns="cohort_index", values="n_customers"
    )
    matrix = matrix.sort_index()

    # Normalise each row by its month-0 cohort size to get retention %.
    cohort_sizes = matrix[0]
    pct = matrix.divide(cohort_sizes, axis=0) * 100
    pct = pct.round(2)

    return matrix, pct


def main():
    print("=" * 60)
    print("STEP 2 — COHORT CONSTRUCTION & RETENTION MATRIX")
    print("=" * 60)

    activity = load_activity()
    print(f"Cohort activity rows: {activity.shape[0]:,}")
    print(f"Distinct cohorts:     {activity['cohort_month'].nunique()}")

    matrix, pct = build_matrices(activity)

    matrix.to_csv(MATRIX_CSV)
    pct.to_csv(PCT_CSV)

    print(f"\nRaw cohort matrix ({matrix.shape[0]} cohorts x {matrix.shape[1]} months):")
    print(matrix.head().to_string())
    print(f"\nRetention % matrix (first rows):")
    print(pct.head().to_string())

    print(f"\nSaved raw matrix      -> {MATRIX_CSV}")
    print(f"Saved retention %     -> {PCT_CSV}")
    return matrix, pct


if __name__ == "__main__":
    main()
