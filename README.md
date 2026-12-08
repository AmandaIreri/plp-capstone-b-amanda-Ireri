# PesaPap Growth Analytics: which acquisition channels bring users who stay?

**Capstone · Track B (Fintech and Mobile Money) · PLP Data Analysis Programme**

## Business problem

PesaPap, a Kenyan mobile-money start-up, spends money on five acquisition channels (Referral, Agent, Organic, Search and Paid Social). The **Head of Growth** must decide how to split next quarter's budget. Signup counts look healthy, but nobody has checked which channels bring users who stay and pay back what they cost.

**Decision:** how to reallocate the acquisition budget.
**Analytical questions:** (1) which channels activate users; (2) which retain them at month 3; (3) does spend pay back; (4) does early activity predict retention; (5) are the differences real or noise?
**Success criteria:** a ranked list of channels by retained users and revenue per shilling spent, a statistically tested conclusion, and a budget move with a quantified, cautious impact.

## Key findings

- **Retention differs fourfold by channel.** Month-3 retention: Referral 66%, Agent 57%, Organic 43%, Search 34%, Paid Social 16% (chi-square = 644, p < 0.001, Cramér's V = 0.36). Referral beats Paid Social by 50 points (95% CI 46 to 54).
- **Cheap signups are not cheap customers.** Cost per retained user is KES 462 in Referral and KES 2,392 in Paid Social. Only Organic (2.40) and Referral (1.46) return more than KES 1 of revenue per KES spent; Paid Social returns 0.26.
- **The first week decides who stays.** Users with 3+ transactions in week 1 are retained at 64% against 27% (an association, to be tested with an experiment).
- **A few users carry the value.** RFM Champions are 16.5% of active users and 40.7% of value.
- **Recommendation:** move 30% of Paid Social and Search spend (about KES 254K a year) to Referral and Agent, in two steps. Estimated gain: 135 to 270 retained users and KES 97K to 193K revenue a year (cautious to optimistic).

Full write-up: [`reports/executive_summary.md`](reports/executive_summary.md). The data is synthetic, so these are results for the case study, not for a real company.

## Tools

Python 3 (pandas, NumPy, SciPy, Matplotlib, openpyxl), SQLite with SQL (joins, `GROUP BY` with `HAVING`, window functions, CTEs), Jupyter notebooks, Excel.

## Repository structure

```
plp-capstone-b-amanda-ireri/
├── README.md                    this file
├── requirements.txt             libraries used
├── data/
│   ├── README.md                source, licence, grain, Ethics and Privacy Statement
│   └── generate_data.py         synthetic data generator (seed 2026)
├── src/
│   ├── cleaning.py              reusable clean_data() returning clean tables + cleaning log
│   ├── viz.py                   shared chart style
│   └── build_reports.py         builds the Excel summary, visual report and slides
├── notebooks/
│   ├── 01_cleaning.ipynb        six-dimension audit, cleaning log, load into SQLite
│   ├── 02_eda.ipynb             univariate, bivariate, segmentation (RFM, cohorts)
│   └── 03_analysis.ipynb        SQL via pd.read_sql, KPI scorecard, statistical tests
├── sql/queries.sql              seven commented queries (Q1 to Q7)
└── reports/
    ├── executive_summary.md     Big Idea, findings, recommendations, impact, limitations
    ├── visual_report.pdf        two-page visual report (KPIs, trend, breakdowns, cohorts)
    ├── slides.pdf               10 slides for the presentation
    ├── stakeholder_summary.xlsx filterable tables for non-technical readers
    ├── cleaning_log.csv, facts.json, tables/, figures/   supporting outputs
```

## How to run

```bash
git clone https://github.com/AmandaIreri/plp-capstone-b-amanda-ireri.git
cd plp-capstone-b-amanda-ireri
pip install -r requirements.txt
jupyter notebook          # run notebooks/01_cleaning, then 02_eda, then 03_analysis (Restart & Run All in each)
```

Run the notebooks **in order**: 01 generates the raw data if it is missing, cleans it and builds `data/pesapap.db`; 02 and 03 read from that database. Notebook 03 ends by writing the executive summary, the Excel summary, `visual_report.pdf` and `slides.pdf`. Generated data and the database are not committed.

## Dashboard / visual report

A two-page visual report with KPI tiles, a trend, breakdowns by channel and a cohort chart is in [`reports/visual_report.pdf`](reports/visual_report.pdf). Live dashboard link: _add Looker Studio link here if you publish one_ (data for it: `reports/tables/`).

## Author

**Amanda Ireri**, Nairobi, Kenya · Data Analysis, Power Learning Project (PLP)
GitHub: https://github.com/AmandaIreri · LinkedIn: https://www.linkedin.com/in/ireri-amanda/
