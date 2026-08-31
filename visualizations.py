"""
visualizations.py
=================
Step 3 of the Cohort Retention Pipeline: Data Visualization & Chart Generation.

Portfolio Visualizations Generated (saved in high-res 150 DPI to outputs/):
    1. retention_heatmap.png  - Annotated color matrix showing retention drop-off per cohort over time.
    2. retention_curves.png   - Decay line curves comparing retention trajectory across major cohorts.
    3. cohort_sizes.png       - Bar chart tracking new customer acquisition volumes over time.

Run standalone:
    python visualizations.py
"""

import os  # System path management

import matplotlib

# Set non-interactive 'Agg' backend BEFORE importing pyplot.
# This prevents GUI display errors on headless servers, CI/CD pipelines, or remote environments.
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # Core plotting API
import pandas as pd              # Data tabular reading
import seaborn as sns            # Statistical visualization library built on Matplotlib

# Setup paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")
MATRIX_CSV = os.path.join(BASE_DIR, "cohort_matrix.csv")
PCT_CSV = os.path.join(BASE_DIR, "cohort_retention_pct.csv")

# Analytical Thresholds & Aesthetics
MIN_COHORT_SIZE = 100  # Filter out tiny, noisy cohorts (e.g. < 100 users) from decay curves
DPI = 150              # Image quality resolution (Dots Per Inch)

# Apply default visual style grid across Seaborn/Matplotlib charts
sns.set_style("whitegrid")


def load_matrices():
    """
    Reads the generated CSV matrices from Step 2 and converts column headers to integers.

    Returns:
        tuple: (raw headcount DataFrame, percentage retention DataFrame)
    """
    # Guard check for CSV files
    if not (os.path.exists(MATRIX_CSV) and os.path.exists(PCT_CSV)):
        raise FileNotFoundError(
            "Cohort matrices not found. Run cohort_analysis.py first."
        )
    
    # Load CSVs with index column set to cohort_month
    matrix = pd.read_csv(MATRIX_CSV, index_col=0)
    pct = pd.read_csv(PCT_CSV, index_col=0)
    
    # CSV column headers load as strings ('0', '1', '2'...). Convert back to integers (0, 1, 2...) for clean numeric indexing.
    matrix.columns = matrix.columns.astype(int)
    pct.columns = pct.columns.astype(int)
    return matrix, pct


def plot_heatmap(pct):
    """
    Chart 1 — Annotated Retention Heatmap.
    Visualizes retention rate (%) across cohorts (Y-axis) and month indices (X-axis).
    Uses Red-Yellow-Green colormap: Green = High retention (100%), Red = Heavy drop-off/churn.
    """
    fig, ax = plt.subplots(figsize=(13, 9))
    
    # Create Seaborn Heatmap
    sns.heatmap(
        pct,
        annot=True,          # Display numeric values inside cells
        fmt=".1f",           # Format text inside cells to 1 decimal place (e.g. 0.5%)
        cmap="RdYlGn",       # Red-Yellow-Green sequential diverging colormap
        linewidths=0.5,      # Thin white border separation between grid cells
        linecolor="white",
        cbar_kws={"label": "Retention %"}, # Colorbar label
        ax=ax,
    )
    
    # Configure Titles and Axis Labels
    ax.set_title(
        "Customer Retention by Monthly Cohort (Olist E-Commerce)",
        fontsize=15,
        fontweight="bold",
        pad=14,
    )
    ax.set_xlabel("Months Since First Order (Cohort Index)", fontsize=12)
    ax.set_ylabel("Cohort Month (First Order)", fontsize=12)
    
    # Adjust layout to eliminate whitespace clipping
    fig.tight_layout()
    
    # Save chart output
    path = os.path.join(OUTPUTS_DIR, "retention_heatmap.png")
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)  # Release figure memory
    return path


def plot_curves(matrix, pct):
    """
    Chart 2 — Cohort Retention Decay Curves.
    Plots retention percentage against month offset as line plots for major cohorts.
    """
    # Identify cohorts with at least MIN_COHORT_SIZE (100) initial customers
    cohort_sizes = matrix[0]
    big = cohort_sizes[cohort_sizes >= MIN_COHORT_SIZE].index

    fig, ax = plt.subplots(figsize=(12, 7))
    
    # Fall back to all cohorts if dataset is very small
    if len(big) == 0:
        big = pct.index
        
    # Plot a line curve for each qualifying cohort
    for cohort in big:
        series = pct.loc[cohort].dropna()
        ax.plot(series.index, series.values, marker="o", markersize=3, label=str(cohort))

    # Configure plot details
    ax.set_title(
        f"Retention Curves by Cohort (cohorts with >= {MIN_COHORT_SIZE} customers)",
        fontsize=15,
        fontweight="bold",
        pad=14,
    )
    ax.set_xlabel("Months Since First Order (Cohort Index)", fontsize=12)
    ax.set_ylabel("Retention %", fontsize=12)
    # Position legend outside the plot box on the right
    ax.legend(title="Cohort Month", bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=8)
    
    fig.tight_layout()
    path = os.path.join(OUTPUTS_DIR, "retention_curves.png")
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_cohort_sizes(matrix):
    """
    Chart 3 — Acquisition Volume Bar Chart.
    Visualizes the raw number of new customers acquired in each cohort month (Month 0).
    """
    cohort_sizes = matrix[0]  # Column 0 represents initial acquisition count

    fig, ax = plt.subplots(figsize=(13, 6))
    
    # Draw vertical bar chart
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
    
    # Add text labels on top of each bar showing exact headcount formatted with commas
    for i, v in enumerate(cohort_sizes.values):
        ax.text(i, v, f"{int(v):,}", ha="center", va="bottom", fontsize=7)
        
    fig.tight_layout()
    path = os.path.join(OUTPUTS_DIR, "cohort_sizes.png")
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    return path


def main():
    """
    Main driver function for Visualization stage.
    """
    print("=" * 60)
    print("STEP 3 — VISUALIZATIONS")
    print("=" * 60)

    # Ensure output directory exists
    os.makedirs(OUTPUTS_DIR, exist_ok=True)
    
    # Load matrices
    matrix, pct = load_matrices()

    # Generate all three charts
    p1 = plot_heatmap(pct)
    print(f"Saved heatmap        -> {p1}")
    p2 = plot_curves(matrix, pct)
    print(f"Saved retention curves -> {p2}")
    p3 = plot_cohort_sizes(matrix)
    print(f"Saved cohort sizes   -> {p3}")


# Execute if run from command line
if __name__ == "__main__":
    main()

