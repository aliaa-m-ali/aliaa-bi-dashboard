# Executive BI Dashboard — Online Retail II

An interactive **Streamlit + Plotly** business intelligence dashboard built on a real
retail transaction dataset (UCI *Online Retail II*). It turns two years of invoices from a
UK online gift retailer into a live decision cockpit: five sidebar filters, five KPI cards
with period-over-period deltas, automated insight callouts, six interactive visuals and a
filtered CSV export.

Built for **BIDM – Section 5, Assignment 3** (OLAP, Interactive BI Dashboards, Git & Cloud
Deployment).

**Live app:** `https://<your-app-name>.streamlit.app` ← replace after you deploy (see [GUIDE_AR.md](GUIDE_AR.md))

---

## Screenshots

| Overview — KPIs, insights, trend & category ranking |
|---|
| ![Overview](screenshots/01_overview.png) |

| Seasonality heatmap | Compare & relate |
|---|---|
| ![Trends](screenshots/02_trends.png) | ![Compare](screenshots/03_compare.png) |

| Drill-down (sunburst + mix) | Market scorecard |
|---|---|
| ![Drill-down](screenshots/04_drilldown.png) | ![Scorecard](screenshots/05_scorecard.png) |

| Filtered data + CSV export |
|---|
| ![Data](screenshots/07_data_export.png) |

---

## What the dashboard does

**Filters (sidebar, all cross-filtering):**

1. **Date range** — any window inside Dec 2009 → Dec 2011.
2. **Market** — United Kingdom / Europe / Rest of World.
3. **Country** — optional narrowing inside the selected markets.
4. **Category** — the 11 product categories.
5. **Customer segment** — New / Returning / Guest.

If a filter combination returns nothing, the app shows a clear warning instead of a Python
traceback (empty-state guard).

**KPI cards (with deltas vs the previous period of equal length):**
Revenue · Orders · Units sold · Average order value · Active customers.

**Automated insights** — rule-based callouts recomputed on every filter change: leading
market and its share, fastest-growing and fastest-declining category vs the previous
period, revenue concentration risk, peak month, guest-checkout exposure, best basket value.

**Visuals:**

| Chart | Business question |
|---|---|
| Dual-axis bars + growth line | Is the business growing, and which months spike? |
| Ranked horizontal bar | Which category carries revenue, and how concentrated is it? |
| Top-10 countries bar | Where does the revenue actually come from? |
| Bubble scatter (log x) | Do high-volume countries also have high basket values? |
| Sunburst (market → category → segment) | Where exactly does the revenue sit when I drill down? |
| 100% stacked bar | How does the product mix differ between markets? |
| Heatmap | When does each category sell? (seasonality) |
| Donut | How much revenue comes from new vs returning vs guest buyers? |
| Scorecard table (progress bar + sparkline) | One row per market: revenue, share, AOV, growth, trend |

Plus a **filtered data table** and a **Download filtered data as CSV** button.

---

## Dataset

**Source:** Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository.
<https://doi.org/10.24432/C5CG6D> — **License: CC BY 4.0** (attribution given in the app
footer and here).

It contains all transactions of a UK-based, registered, non-store online retailer selling
all-occasion gift-ware between **01/12/2009 and 09/12/2011** — 1,067,371 raw rows, 5,852
customers, 43 countries.

**Cleaning (`scripts/prepare_data.py`):** keeps real sales lines only — positive quantity,
positive price, a product description, and no postage, manual adjustments, bank charges,
samples or fees (stock codes like `POST`, `DOT`, `M`, `C2`, `BANK CHARGES`, `AMAZONFEE`).
Cancellation invoices (prefix `C`) and returns (negative quantity) are excluded, because a
BI dashboard measures delivered demand. That leaves **1,036,877 line items, £20.1M revenue,
39,516 invoices**.

**Derived dimensions** (the original file has no category or segment column):

| Column | Rule |
|---|---|
| `market` | `United Kingdom`, `Europe` (EU + EEA countries), `Rest of World` |
| `category` | keyword map on the product description (11 categories + *Other*, ~90% of revenue classified) |
| `segment` | per invoice: `New` (customer's first purchase), `Returning`, `Guest` (no customer ID) |

**Why two data files?** Revenue, units and line items add up across any dimension, so they
live in a daily fact table. Order counts and customer counts do **not** add up (one invoice
can contain several categories), so they live in a separate one-row-per-invoice table. That
keeps every KPI correct under every filter instead of silently double counting.

| File | Grain | Rows | Size |
|---|---|---|---|
| `data/sales_fact.csv` | date × market × country × category × segment | 32,050 | 2.3 MB |
| `data/orders.csv` | one row per invoice | 39,516 | 6.1 MB |

Currency is **GBP (£)**.

---

## Project structure

```
bidm-bi-app/
├── app.py                  # the Streamlit dashboard
├── requirements.txt        # cloud dependencies
├── .streamlit/
│   └── config.toml         # dark executive theme
├── data/
│   ├── sales_fact.csv      # daily fact table (committed, ~2 MB)
│   └── orders.csv          # invoice-level table (committed, ~6 MB)
├── scripts/
│   └── prepare_data.py     # reproducible cleaning + aggregation from the raw workbook
├── screenshots/            # images used in this README
├── GUIDE_AR.md             # step-by-step upload & deploy guide (Egyptian Arabic)
├── SHARH_AR.md             # code walkthrough & defence notes (Egyptian Arabic)
└── .gitignore
```

---

## Run it locally

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Then open <http://localhost:8501>.

To rebuild the data files from scratch:

```bash
pip install openpyxl
# download https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip and unzip it
python scripts/prepare_data.py --raw online_retail_II.xlsx
```

---

## Deploy

Streamlit Community Cloud (free, auto-redeploys on every `git push`):

1. Push this folder to a **public** GitHub repository.
2. Go to <https://share.streamlit.io>, sign in with GitHub.
3. **Create app** → pick the repo, branch `main`, main file `app.py` → **Deploy**.
4. Copy the public URL into the top of this README.

The Arabic walkthrough with every click is in **[GUIDE_AR.md](GUIDE_AR.md)**.

---

## Three actionable business recommendations

1. **Protect Q4 and stock the growth category.** November alone carries ~15% of the last
   12 months' revenue, and *Bags & Storage* grew +15% against the previous year (£1.26M →
   £1.45M). Pre-build stock and staffing for October–November around the fast movers
   instead of spreading inventory evenly across the year.
2. **Stop the *Jewellery & Accessories* slide.** It fell 33% year over year (£188.5K →
   £127.1K) while total revenue was flat. Review price points, stock availability and
   returns on the top 20 codes before the next buying cycle — a flat year hides this loss.
3. **Sell internationally on value, not volume.** Europe + Rest of World are only ~15% of
   revenue but their basket value is £830 and £1,303 against £476 in the UK. Target the
   existing wholesale accounts in EIRE, Netherlands and Germany with tiered volume pricing
   rather than discounting to UK-sized baskets.

---

## Notes for the reviewer

- No hardcoded local paths: every file is read through `Path(__file__).parent`.
- Heavy work is cached with `@st.cache_data`, so filter clicks stay instant.
- `.venv/`, `__pycache__/`, `secrets.toml` and the raw 43 MB workbook are git-ignored.
- The dashboard is fully data-driven: no KPI value is typed into the code.

## Citation

> Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository.
> https://doi.org/10.24432/C5CG6D (CC BY 4.0)
