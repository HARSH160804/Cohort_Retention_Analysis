"""
run_all.py
==========
Orchestrates the full cohort retention pipeline in order:

    data_loader -> cohort_analysis -> visualizations -> insights

Each step prints a status banner before and after it runs. Run with:
    python run_all.py
"""

import time

import cohort_analysis
import data_loader
import insights
import visualizations

STEPS = [
    ("Data loading & cleaning", data_loader.main),
    ("Cohort construction & retention matrix", cohort_analysis.main),
    ("Visualizations", visualizations.main),
    ("Business insights", insights.main),
]


def main():
    print("\n" + "#" * 60)
    print("# COHORT RETENTION ANALYSIS — FULL PIPELINE")
    print("#" * 60 + "\n")

    for i, (name, fn) in enumerate(STEPS, 1):
        print(f"\n>>> [{i}/{len(STEPS)}] STARTING: {name} ...")
        start = time.time()
        fn()
        print(f"<<< [{i}/{len(STEPS)}] DONE: {name} ({time.time() - start:.1f}s)")

    print("\n" + "#" * 60)
    print("All done. Open cohort_analysis.ipynb for the full analysis.")
    print("#" * 60)


if __name__ == "__main__":
    main()
