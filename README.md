# 🛒 Customer Cohort Retention Analysis
## Olist Brazilian E-Commerce | Python · SQL · Pandas · Seaborn

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-2.x-150458?logo=pandas&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green.svg)

---

## 📌 Business Problem

For a food-delivery or e-commerce marketplace, acquiring a customer is only worth it if that customer comes back. The real question is **not "how many orders did we get?" but "when — and how badly — do we lose customers after their first order, and is there a window where intervention could still save them?"** This analysis tracks 95K+ delivered Olist orders to pinpoint exactly where retention breaks down and what it would take to fix it.

---

## 📊 Key Findings

- **98.2% One-Time Buyers** — nearly the entire customer base places a single order and never returns within the 12-month window, making repeat-purchase rate the single largest untapped lever on revenue.
- **0.5% Month-1 Retention** — only about **1 in 200** customers places a second order the month after their first; the rest go dormant immediately.
- **Flat for Two Years (R² = 0.02)** — retention has neither improved nor declined as the business scaled, so the ~99.5% first-order drop-off is structural, not seasonal — it will take a deliberate intervention, not time, to shift it.
- **1.6× Best-vs-Median Cohort Gap** — the June 2017 cohort retained **1.6× the median** at Month 3 while February 2017 bottomed out at just 0.2% Month-1, proving acquisition *quality* varies meaningfully month to month.

---

## 🔍 Methodology

A **cohort** is a group of customers bucketed by the month they placed their first order — their acquisition "batch." Each customer's **`cohort_month`** is the month of their earliest delivered order; their **`cohort_index`** is the whole number of months elapsed between any later order and that first order (index 0 = acquisition month, always 100%; index 1 = the next calendar month, out to 11). Only **delivered** orders are counted — cancelled or undelivered orders never became revenue and would inflate both cohort size and retention. Cohort assignment and the month-offset arithmetic are built in **SQL using common-table-expressions (CTEs)** against a local SQLite database, then pivoted into a retention matrix in Pandas. Duplicate orders within the same customer-month are collapsed so retention answers a clean yes/no question: *did the customer return that month?*

---

## 📈 Visualizations

### Retention Heatmap
![Retention Heatmap](outputs/retention_heatmap.png)
*The first column is uniformly dark green (100% by definition) — and then the entire grid turns red. Across every one of the 23 monthly cohorts, retention collapses to well under 1% by Month 1 and never recovers, the unmistakable signature of a one-and-done business.*

### Retention Curves by Cohort
![Retention Curves](outputs/retention_curves.png)
*Every cohort with ≥100 customers plunges almost vertically from 100% to under 1% between Month 0 and Month 1, then flatlines along the bottom. The mid-2017 cohorts (e.g. June 2017) sit marginally above the pack, hinting that those acquisition months brought slightly stickier customers worth reverse-engineering.*

### New Customer Acquisition by Cohort
![Cohort Sizes](outputs/cohort_sizes.png)
*Acquisition climbs steadily from late 2016 into 2018 — meaning a growing base of new customers is pouring into the funnel and leaking straight back out, which is precisely what makes fixing retention the highest-value problem.*

---

## 💡 Business Recommendations

1. **Launch a Day-20–25 re-engagement campaign.** Month-1 retention of 0.5% marks the steepest point of churn, so a timed reminder plus a first-repeat incentive (free delivery or a small discount) that lands *before* the customer goes dormant is the highest-leverage intervention available. Validate it as a holdout A/B test on the next acquisition cohort.

2. **Investigate the June 2017 cohort and reallocate spend toward what produced it.** With the best cohort retaining 1.6× the median at Month 3, a better-retaining customer is demonstrably acquirable — audit that month's channel mix, promotions, and product categories, then shift budget toward the winning source rather than buying more low-retention volume.

3. **Prioritise a loyalty or subscription motion against the 98.2% one-time-buyer base.** Because nearly the entire base buys exactly once, a structured repeat mechanism (points, tiered rewards, or a category subscription) targets the single largest pool of latent revenue; even a few points of repeat-rate lift compounds directly on a rising acquisition base.

---

## 🛠 Tech Stack

- **Language:** Python 3.9+
- **Data manipulation:** Pandas, NumPy
- **Database:** SQLite (cohort logic via SQL CTEs)
- **Visualisation:** Matplotlib, Seaborn
- **Statistics:** SciPy (linear-regression trend test)
- **Notebook:** Jupyter

---

## 🚀 How to Run

```bash
git clone <repo-url>
cd cohort-retention-analysis
pip install -r requirements.txt
# Place the Olist CSVs in the data/ folder:
#   data/olist_orders_dataset.csv
#   data/olist_customers_dataset.csv
python run_all.py
```

Then open `cohort_analysis.ipynb` for the full annotated analysis.

---

## 📁 Project Structure

```
cohort-retention-analysis/
├── data/
│   ├── olist_orders_dataset.csv        ← place this file here
│   └── olist_customers_dataset.csv     ← place this file here
├── outputs/
│   ├── retention_heatmap.png
│   ├── retention_curves.png
│   └── cohort_sizes.png
├── data_loader.py            # clean + merge raw CSVs → SQLite
├── cohort_analysis.py        # SQL CTE cohort build + retention matrix
├── visualizations.py         # heatmap, curves, cohort-size charts
├── insights.py               # computes the 5 findings → insights.txt
├── cohort_analysis.ipynb     # full case-study notebook (main artifact)
├── run_all.py                # runs the entire pipeline end to end
├── requirements.txt
├── cohort_matrix.csv         # generated: raw returning-customer counts
├── cohort_retention_pct.csv  # generated: retention % matrix
├── insights.txt              # generated: business findings
└── README.md
```

---

## 📄 Resume Bullets

- Conducted a customer cohort retention analysis on 95K+ delivered e-commerce orders using Python, SQL (CTEs), and Pandas, quantifying a 98.2% one-time-buyer rate and 0.5% Month-1 retention, and surfacing a Day-20–25 re-engagement window as the highest-leverage intervention.
- Built an end-to-end retention analytics pipeline (data cleaning → SQLite cohort logic → Seaborn heatmap and decay curves → automated insight generation) that diagnosed a statistically flat two-year retention trend (R² = 0.02) and produced three prioritised, A/B-testable growth recommendations for CRM and acquisition strategy.
