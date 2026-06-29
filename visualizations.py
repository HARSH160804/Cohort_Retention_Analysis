"""
visualizations.py
=================
Step 3 of the pipeline.

Reads the cohort matrices produced by cohort_analysis.py and renders three
portfolio charts into outputs/ at 150 DPI:

    retention_heatmap.png  - annotated retention % by cohort and month-offset
    retention_curves.png   - retention decay curve per cohort (>= 100 customers)
    cohort_sizes.png       - new customers acquired per cohort month

Run standalone (requires cohort_matrix.csv / cohort_retention_pct.csv):
    python visualizations.py
"""

import os

import matplotlib

matplotlib.use("Agg")  # headless-safe backend for saving files
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")
MATRIX_CSV = os.path.join(BASE_DIR, "cohort_matrix.csv")
PCT_CSV = os.path.join(BASE_DIR, "cohort_retention_pct.csv")

MIN_COHORT_SIZE = 100  # only chart cohorts with enough customers to be meaningful
DPI = 150

sns.set_style("whitegrid")


def load_matrices():
    if not (os.path.exists(MATRIX_CSV) and os.path.exists(PCT_CSV)):
        raise FileNotFoundError(
            "Cohort matrices not found. Run cohort_analysis.py first."
        )
    matrix = pd.read_csv(MATRIX_CSV, index_col=0)
    pct = pd.read_csv(PCT_CSV, index_col=0)
    # Column headers come back as strings from CSV; make them integers for sorting.
    matrix.columns = matrix.columns.astype(int)
    pct.columns = pct.columns.astype(int)
    return matrix, pct


def plot_heatmap(pct):
    """Chart 1 — annotated retention heatmap, red (low) to green (high)."""
    fig, ax = plt.subplots(figsize=(13, 9))
    sns.heatmap(
        pct,
        annot=True,
        fmt=".1f",
        cmap="RdYlGn",
        linewidths=0.5,
        linecolor="white",
        cbar_kws={"label": "Retention %"},
        ax=ax,
    )
    ax.set_title(
        "Customer Retention by Monthly Cohort (Olist E-Commerce)",
        fontsize=15,
        fontweight="bold",
        pad=14,
    )
    ax.set_xlabel("Months Since First Order (Cohort Index)", fontsize=12)
    ax.set_ylabel("Cohort Month (First Order)", fontsize=12)
    fig.tight_layout()
    path = os.path.join(OUTPUTS_DIR, "retention_heatmap.png")
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_curves(matrix, pct):
    """Chart 2 — retention decay curves, one line per sizeable cohort."""
    cohort_sizes = matrix[0]
    big = cohort_sizes[cohort_sizes >= MIN_COHORT_SIZE].index

    fig, ax = plt.subplots(figsize=(12, 7))
    if len(big) == 0:
        # Fall back to all cohorts if none clear the threshold (small samples).
        big = pct.index
    for cohort in big:
        series = pct.loc[cohort].dropna()
        ax.plot(series.index, series.values, marker="o", markersize=3, label=str(cohort))

    ax.set_title(
        f"Retention Curves by Cohort (cohorts with >= {MIN_COHORT_SIZE} customers)",
        fontsize=15,
        fontweight="bold",
        pad=14,
    )
    ax.set_xlabel("Months Since First Order (Cohort Index)", fontsize=12)
    ax.set_ylabel("Retention %", fontsize=12)
    ax.legend(title="Cohort Month", bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=8)
    fig.tight_layout()
    path = os.path.join(OUTPUTS_DIR, "retention_curves.png")
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_cohort_sizes(matrix):
    """Chart 3 — new customers acquired per cohort month."""
    cohort_sizes = matrix[0]

    fig, ax = plt.subplots(figsize=(13, 6))
    ax.bar(range(len(cohort_sizes)), cohort_sizes.values, color="#2c7fb8")
    ax.set_xticks(range(len(cohort_sizes)))
    ax.set_xticklabels(cohort_sizes.index, rotation=45, ha="right", fontsize=9)
    ax.set_title(
        "New Customers Acquired per Cohort Month",
        fontsize=15,
        fontweight="bold",
        pad=14,
    )
    ax.set_xlabel("Cohort Month", fontsize=12)
    ax.set_ylabel("New Customers", fontsize=12)
    for i, v in enumerate(cohort_sizes.values):
        ax.text(i, v, f"{int(v):,}", ha="center", va="bottom", fontsize=7)
    fig.tight_layout()
    path = os.path.join(OUTPUTS_DIR, "cohort_sizes.png")
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    return path


def main():
    print("=" * 60)
    print("STEP 3 — VISUALIZATIONS")
    print("=" * 60)

    os.makedirs(OUTPUTS_DIR, exist_ok=True)
    matrix, pct = load_matrices()

    p1 = plot_heatmap(pct)
    print(f"Saved heatmap        -> {p1}")
    p2 = plot_curves(matrix, pct)
    print(f"Saved retention curves -> {p2}")
    p3 = plot_cohort_sizes(matrix)
    print(f"Saved cohort sizes   -> {p3}")


if __name__ == "__main__":
    main()
