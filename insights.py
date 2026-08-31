"""
insights.py
===========
Step 4 of the Cohort Retention Pipeline: Automated Statistical & Business Insight Generation.

Analytical Engine Purpose:
- Dynamically computes 5 core business metrics from retention matrices without hardcoded numbers:
    a. Average Month-1 retention rate (quantifies steep initial churn).
    b. Best-performing acquisition cohort at Month 3 (and multiplier vs median cohort).
    c. Weakest acquisition cohort at Month 1.
    d. Retention stability trend across time (Linear regression via SciPy `linregress` to measure slope & R^2).
    e. Overall proportion of one-time buyers (customers seen only at Month 0).
- Writes findings to `insights.txt` in the project root folder.

Run standalone:
    python insights.py
"""

import os  # System file path utility

import pandas as pd     # Tabular matrix operations
from scipy import stats  # Scientific computing module used for statistical linear regression (`stats.linregress`)

# Path setup
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MATRIX_CSV = os.path.join(BASE_DIR, "cohort_matrix.csv")
PCT_CSV = os.path.join(BASE_DIR, "cohort_retention_pct.csv")
INSIGHTS_TXT = os.path.join(BASE_DIR, "insights.txt")

# Cohort size threshold filter:
# Cohorts with fewer than 100 initial customers are excluded from statistical averages/trends.
# Why? A tiny early cohort with 2 customers where 1 returns gives a misleading 50% retention rate,
# which distorts averages and linear regression slopes.
MIN_COHORT_SIZE = 100


def load_matrices():
    """
    Loads saved retention CSV files and standardizes column headers to integers.

    Returns:
        tuple: (raw headcount DataFrame, retention percentage DataFrame)
    """
    if not (os.path.exists(MATRIX_CSV) and os.path.exists(PCT_CSV)):
        raise FileNotFoundError("Cohort matrices not found. Run cohort_analysis.py first.")
    matrix = pd.read_csv(MATRIX_CSV, index_col=0)
    pct = pd.read_csv(PCT_CSV, index_col=0)
    matrix.columns = matrix.columns.astype(int)
    pct.columns = pct.columns.astype(int)
    return matrix, pct


def compute_insights(matrix, pct):
    """
    Performs data science computations and generates business insight strings for each finding.

    Args:
        matrix (DataFrame): Headcount retention matrix.
        pct (DataFrame): Percentage retention matrix.

    Returns:
        list: Formatted natural-language insight strings.
    """
    lines = []

    # 1. Filter out statistically noisy early/small cohorts (< 100 customers)
    cohort_sizes = matrix[0]
    reliable_idx = cohort_sizes[cohort_sizes >= MIN_COHORT_SIZE].index
    
    # Fall back to all cohorts if dataset has fewer than 2 large cohorts
    if len(reliable_idx) < 2:
        reliable_idx = pct.index
    
    rpct = pct.loc[reliable_idx]
    n_excluded = len(pct.index) - len(reliable_idx)

    # --- Finding A: Average Month-1 Retention -------------------
    # Extract Month 1 column from reliable cohort subset
    m1 = rpct[1].dropna() if 1 in rpct.columns else pd.Series(dtype=float)
    avg_m1 = m1.mean()
    not_return = 100 - avg_m1 if avg_m1 == avg_m1 else 100.0  # Calculate non-returning churn %

    excl_note = (
        f" (averaged over the {len(reliable_idx)} cohorts with >= {MIN_COHORT_SIZE} "
        f"customers; {n_excluded} tiny early cohorts excluded as noise)"
        if n_excluded > 0
        else ""
    )
    lines.append(
        f"Average Month-1 retention is {avg_m1:.1f}% - roughly {not_return:.0f}% of "
        f"customers do not place a second order in the month after their first"
        f"{excl_note}. That points to a strong one-and-done pattern; a re-engagement "
        f"push (reminder + incentive) around Day 20-25 post-purchase is the highest-"
        f"leverage lever."
    )

    # --- Finding B: Best Cohort by Month-3 Retention -------------------------------
    if 3 in rpct.columns and rpct[3].notna().any():
        m3 = rpct[3].dropna()
        best_cohort = m3.idxmax()  # Index (YYYY-MM) of max Month-3 retention
        best_val = m3.max()        # Value of max retention rate
        med_m3 = m3.median()       # Median retention across all cohorts at Month 3
        
        # Calculate performance multiplier relative to median cohort
        vs = (
            f"{best_val / med_m3:.1f}x the median cohort's {med_m3:.1f}%"
            if med_m3 > 0
            else "the strongest in the data"
        )
        lines.append(
            f"The best-performing cohort is {best_cohort}, retaining {best_val:.1f}% "
            f"of its customers at Month 3 - {vs}. Worth investigating what was "
            f"different about that month's acquisition mix or promotions and "
            f"replicating it."
        )
    else:
        lines.append(
            "Month-3 retention could not be computed - too few cohorts have 3+ "
            "months of history in the data window."
        )

    # --- Finding C: Worst Cohort by Month-1 Retention ------------------------------
    if not m1.empty:
        worst_cohort = m1.idxmin() # Identify lowest Month-1 cohort key
        worst_val = m1.min()       # Minimum retention percentage
        lines.append(
            f"The weakest cohort is {worst_cohort}, with just {worst_val:.1f}% Month-1 "
            f"retention. Cohorts acquired in low-retention months are candidates for a "
            f"review of acquisition channel quality and first-order experience."
        )
    else:
        lines.append("Month-1 retention could not be computed for any cohort.")

    # --- Finding D: Trend of Month-1 Retention Over Time (Linear Regression) -------
    if len(m1) >= 2:
        # SciPy Ordinary Least Squares (OLS) Linear Regression:
        # X = sequential integer time indices [0, 1, 2, ... N]
        # Y = Month-1 retention percentage values
        slope, intercept, r, p, se = stats.linregress(list(range(len(m1))), m1.values)
        r2 = r ** 2  # Coefficient of Determination (R^2): percentage of variance explained by model

        # Statistical Thresholding:
        # If R^2 < 0.20 or slope is negligible (< 0.01 percentage points/month), retention is statistically FLAT.
        if r2 < 0.20 or abs(slope) < 0.01:
            lines.append(
                f"Month-1 retention is essentially flat over the period (linear slope = "
                f"{slope:+.3f} pts per cohort month, R^2 = {r2:.2f} - statistically "
                f"negligible). The takeaway: nothing done so far has moved repeat "
                f"behaviour, so it will take a deliberate intervention - not time - to "
                f"shift it."
            )
        else:
            direction = "improving" if slope > 0 else "declining"
            lines.append(
                f"Month-1 retention is {direction} over time (linear slope = "
                f"{slope:+.3f} percentage points per cohort month, R^2 = {r2:.2f}). "
                + (
                    "Recent customer quality is trending up - keep doing what is working."
                    if slope > 0
                    else "Each new cohort is slightly harder to retain; revisit onboarding "
                    "and the post-first-order journey before scaling spend."
                )
            )
    else:
        lines.append("Not enough cohorts to establish a Month-1 retention trend.")

    # --- Finding E: Share of One-Time Buyers ---------------------------------------
    # Total new customers acquired across all cohorts (sum of Month 0 column)
    cohort0 = matrix[0].sum()
    
    # Total repeat customer visits recorded in Month 1 through Month 11
    returned_any = matrix.drop(columns=[0]).sum().sum() if matrix.shape[1] > 1 else 0
    
    # Upper-bound repeat customer count by cohort 0 size
    repeat_customers = min(returned_any, cohort0)
    
    # Compute One-Time Buyer Percentage: (1 - Repeat Users / Total Acquired Users) * 100
    one_time_pct = (1 - repeat_customers / cohort0) * 100 if cohort0 else 0
    
    lines.append(
        f"About {one_time_pct:.1f}% of acquired customers are one-time buyers who "
        f"never return within the 12-month window. Lifting even a few points of "
        f"repeat rate via loyalty rewards or subscription offers would compound "
        f"directly into revenue."
    )

    return lines


def write_insights(lines, path=INSIGHTS_TXT):
    """
    Writes the list of calculated insight lines to a structured text file (insights.txt).

    Args:
        lines (list): Text sentences derived from compute_insights().
        path (str): Output text file destination path.
    """
    header = (
        "CUSTOMER COHORT RETENTION - BUSINESS INSIGHTS\n"
        "Olist Brazilian E-Commerce\n"
        + "=" * 60
        + "\n\n"
    )
    body = "\n\n".join(f"{i+1}. {line}" for i, line in enumerate(lines))
    with open(path, "w") as f:
        f.write(header + body + "\n")
    return path


def main():
    """
    Main driver function for Business Insight stage.
    """
    print("=" * 60)
    print("STEP 4 — BUSINESS INSIGHTS")
    print("=" * 60)

    # Load data
    matrix, pct = load_matrices()
    
    # Calculate statistics & generate text
    lines = compute_insights(matrix, pct)

    # Console display
    for i, line in enumerate(lines, 1):
        print(f"\n{i}. {line}")

    # Write to text file
    path = write_insights(lines)
    print(f"\nSaved insights -> {path}")
    return lines


# Execute if run from command line
if __name__ == "__main__":
    main()

