"""
run_all.py
==========
Pipeline Orchestrator / Master Runner Script

Purpose:
    Executes the entire end-to-end cohort retention analysis pipeline sequentially:
    1. Data Loading & Cleaning (data_loader.py)
    2. SQL-based Cohort Construction & Matrix Generation (cohort_analysis.py)
    3. Portfolio Chart Generation (visualizations.py)
    4. Business Insights & Hypothesis Testing (insights.py)

Usage:
    python run_all.py
"""

import time  # Standard Python module used to track execution runtime for each step

# Import custom pipeline modules containing main() entry functions
import cohort_analysis
import data_loader
import insights
import visualizations

# Pipeline definition: A sequence of tuples containing:
# 1. Human-readable step title (for logging/console feedback)
# 2. Reference to the executable main function for that step
STEPS = [
    ("Data loading & cleaning", data_loader.main),
    ("Cohort construction & retention matrix", cohort_analysis.main),
    ("Visualizations", visualizations.main),
    ("Business insights", insights.main),
]


def main():
    """
    Main driver function that iterates through each module step,
    executes its main function, and measures execution time in seconds.
    """
    print("\n" + "#" * 60)
    print("# COHORT RETENTION ANALYSIS — FULL PIPELINE")
    print("#" * 60 + "\n")

    # Enumerate through STEPS starting at index 1 for user-friendly logging
    for i, (name, fn) in enumerate(STEPS, 1):
        print(f"\n>>> [{i}/{len(STEPS)}] STARTING: {name} ...")
        start = time.time()  # Capture current epoch time before running step
        
        # Execute the module's main() function
        fn()
        
        # Calculate and display elapsed time in seconds
        elapsed = time.time() - start
        print(f"<<< [{i}/{len(STEPS)}] DONE: {name} ({elapsed:.1f}s)")

    print("\n" + "#" * 60)
    print("All done. Open cohort_analysis.ipynb for the full analysis.")
    print("#" * 60)


# Standard Python boilerplate: Only run main() if this script is executed directly
if __name__ == "__main__":
    main()

