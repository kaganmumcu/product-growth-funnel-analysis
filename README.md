# Product Growth Funnel: More Traffic, Less Conversion

A compact, portfolio-ready data science project that uses **Python + SQLite** to diagnose acquisition-channel performance across an eight-week synthetic product-growth dataset.

The central question is simple: **which channel needs intervention before the team invests in more growth?**

> The dataset is synthetic. It demonstrates a reproducible workflow and does not describe a real business.

## Headline finding

Paid Search traffic grew, but its quality deteriorated:

- Signups increased **47.2%** from the first week to the last.
- Paid conversions fell from **60 to 49**.
- Signup-to-paid conversion fell from **16.7% to 9.2%**.
- Support tickets increased **160%**.

At the same time, Referral and Partners maintained weighted conversion rates near 29–30%. The recommended next step is to stop aggressive Paid Search scaling, segment the weak traffic, and run a focused recovery test.

![Weekly paid conversion rate by channel](outputs/charts/conversion_trend.svg)

## What is inside

```text
.
├── data/                         # Synthetic source CSV
├── notebooks/                    # Executed, reader-facing analysis
├── outputs/charts/               # Dependency-free SVG charts
├── report/                       # Portable HTML report + canonical artifact
├── results/                      # Reproducible result snapshot
├── sql/                          # SQLite analytical model
├── src/                          # Validation, analysis, chart, and report code
└── tests/                        # Calculation and reconciliation checks
```

## Methods

- Loads typed CSV rows with Python's standard library.
- Validates nulls, duplicate keys, negative values, funnel ordering, and the complete week-channel grid.
- Calculates weighted funnel rates in SQLite; it never averages pre-computed weekly percentages.
- Compares signup growth, activation, paid conversion, revenue per signup, and support tickets per 100 signups.
- Sizes a Paid Search recovery scenario without presenting it as a causal forecast.

## Key visuals

### Weighted conversion efficiency

![Weighted paid conversion by channel](outputs/charts/channel_conversion.svg)

### Normalized support burden

![Support tickets per 100 signups](outputs/charts/support_burden.svg)

## Run locally

The core pipeline uses only Python's standard library:

```bash
python3 -m src.pipeline
python3 -m unittest discover -s tests -v
```

To execute the notebook:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
jupyter nbconvert --execute --to notebook --inplace notebooks/product_growth_funnel_analysis.ipynb
```

Then open:

- `notebooks/product_growth_funnel_analysis.ipynb` for the full analysis walkthrough.
- `report/report.html` for the self-contained stakeholder report.

## Caveats

- Aggregate channel-week data cannot establish causality or statistical significance.
- No ad spend, CAC, margin, refund, retention, or user-level cohort data is available.
- The recovery scenario holds traffic volume and revenue per paid conversion constant.

## Suggested extension

Add campaign, keyword, device, geography, landing-page, and support-ticket-theme fields; then build a user-level experiment readout with CAC and retention guardrails.

## License

MIT
