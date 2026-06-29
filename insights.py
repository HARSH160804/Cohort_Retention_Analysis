"""
insights.py
===========
Step 4 of the pipeline.

Turns the retention matrices into five business-readable findings and writes them
to insights.txt in the project root. Each metric is computed from the data — no
numbers are hardcoded.

Findings:
    a. Average Month-1 retention across all cohorts
    b. Best cohort by Month-3 retention
    c. Worst cohort by Month-1 retention
    d. Trend of Month-1 retention over time (linear regression slope)
    e. Share of one-time buyers (customers seen only at cohort index 0)

Run standalone (requires the cohort matrices):
    python insights.py
"""

import os

import pandas as pd
from scipy import stats

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MATRIX_CSV = os.path.join(BASE_DIR, "cohort_matrix.csv")
PCT_CSV = os.path.join(BASE_DIR, "cohort_retention_pct.csv")
INSIGHTS_TXT = os.path.join(BASE_DIR, "insights.txt")

# Cohort-comparison metrics (average / best / worst / trend) are computed only on
# cohorts of at least this size. Tiny cohorts (e.g. the first months of the data,
# which can have a single customer) produce meaningless 0% or 100% retention that
# would otherwise dominate an unweighted average and distort the trend line. This
# matches the threshold used for the retention-curve chart.
MIN_COHORT_SIZE = 100


def load_matrices():
    if not (os.path.exists(MATRIX_CSV) and os.path.exists(PCT_CSV)):
        raise FileNotFoundError("Cohort matrices not found. Run cohort_analysis.py first.")
    matrix = pd.read_csv(MATRIX_CSV, index_col=0)
    pct = pd.read_csv(PCT_CSV, index_col=0)
    matrix.columns = matrix.columns.astype(int)
    pct.columns = pct.columns.astype(int)
    return matrix, pct


def compute_insights(matrix, pct):
    """Return a list of business-readable sentences (one per finding)."""
    lines = []

    # Restrict cohort-comparison metrics to reliably-sized cohorts so a single
    # tiny early cohort can't swing the average / best / worst / trend. Fall back
    # to all cohorts only if nothing clears the bar (very small datasets).
    cohort_sizes = matrix[0]
    reliable_idx = cohort_sizes[cohort_sizes >= MIN_COHORT_SIZE].index
    if len(reliable_idx) < 2:
        reliable_idx = pct.index
    rpct = pct.loc[reliable_idx]
    n_excluded = len(pct.index) - len(reliable_idx)

    # --- a. Average Month-1 retention across all cohorts -------------------
    m1 = rpct[1].dropna() if 1 in rpct.columns else pd.Series(dtype=float)
    avg_m1 = m1.mean()
    not_return = 100 - avg_m1 if avg_m1 == avg_m1 else 100.0  # guard NaN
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

    # --- b. Best cohort by Month-3 retention -------------------------------
    if 3 in rpct.columns and rpct[3].notna().any():
        m3 = rpct[3].dropna()
        best_cohort = m3.idxmax()
        best_val = m3.max()
        med_m3 = m3.median()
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

    # --- c. Worst cohort by Month-1 retention ------------------------------
    if not m1.empty:
        worst_cohort = m1.idxmin()
        worst_val = m1.min()
        lines.append(
            f"The weakest cohort is {worst_cohort}, with just {worst_val:.1f}% Month-1 "
            f"retention. Cohorts acquired in low-retention months are candidates for a "
            f"review of acquisition channel quality and first-order experience."
        )
    else:
        lines.append("Month-1 retention could not be computed for any cohort.")

    # --- d. Trend of Month-1 retention over time ---------------------------
    if len(m1) >= 2:
        slope, intercept, r, p, se = stats.linregress(list(range(len(m1))), m1.values)
        r2 = r ** 2
        # A tiny slope on a near-zero R^2 is noise, not a trend. Report it as flat
        # rather than overclaiming "improving" / "declining" off statistical static.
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

    # --- e. Share of one-time buyers ---------------------------------------
    # A customer is one-time if they appear only at cohort index 0, i.e. the
    # total returning-customer count across index 1+ is what came back.
    cohort0 = matrix[0].sum()
    returned_any = matrix.drop(columns=[0]).sum().sum() if matrix.shape[1] > 1 else 0
    # Returning customers are bounded by cohort0; one-time share is the remainder.
    repeat_customers = min(returned_any, cohort0)
    one_time_pct = (1 - repeat_customers / cohort0) * 100 if cohort0 else 0
    lines.append(
        f"About {one_time_pct:.1f}% of acquired customers are one-time buyers who "
        f"never return within the 12-month window. Lifting even a few points of "
        f"repeat rate via loyalty rewards or subscription offers would compound "
        f"directly into revenue."
    )

    return lines


def write_insights(lines, path=INSIGHTS_TXT):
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
    print("=" * 60)
    print("STEP 4 — BUSINESS INSIGHTS")
    print("=" * 60)

    matrix, pct = load_matrices()
    lines = compute_insights(matrix, pct)

    for i, line in enumerate(lines, 1):
        print(f"\n{i}. {line}")

    path = write_insights(lines)
    print(f"\nSaved insights -> {path}")
    return lines


if __name__ == "__main__":
    main()
