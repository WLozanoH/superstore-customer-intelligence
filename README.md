# Superstore Customer Intelligence

> End-to-end commercial analytics case study combining a validated Python pipeline (ETL, profitability, RFM, K-Means segmentation) with an interactive Power BI report built for executive decision-making.

![Monthly sales and profit trend](docs/images/executive-summary/monthly-sales-profit-trend.png)

*Sales recovered after 2015 and grew strongly in 2016–2017, but profit did not grow at the same pace: margin compressed in the final year and several months closed with negative profit.*

---

## Business Problem & Objectives

A US retail superstore (the public Superstore dataset) sells across four regions, three product categories and three customer segments. Like many distributors, it can grow revenue through promotions and discounts without protecting profitability. Management needs to answer four practical questions:

- **Where is money actually made and lost?** Sales volume is not the same as profit: a category, region or product can sell a lot and still erode margin.
- **Which customers create the most value?** Not every high-revenue customer is profitable, and not every profitable customer is a frequent buyer.
- **Can customers be grouped into actionable profiles?** Marketing and account teams need understandable groups, not just a ranked list.
- **What is the observed relationship between discounts and profit?** Discounting appears to drive volume, but management needs evidence of the trade-off before changing pricing policy.

**Analytical objectives**

1. Clean and validate the raw data, document every data-quality decision and produce reproducible analytical tables.
2. Measure revenue, profit and aggregated margin across time, geography, customer segments, categories, subcategories and products.
3. Build customer-level RFM metrics (recency, frequency, monetary value) and keep profit as a separate value dimension.
4. Segment customers with K-Means, evaluate solution quality and stability, and describe each cluster in business language.
5. Quantify the observational association between discounts and profit without claiming causality.
6. Deliver the results in an interactive Power BI report with reconciled totals.

**Expected business value:** prioritise commercial actions where they protect margin, focus retention and account efforts on genuinely valuable customers, and create an auditable baseline for future pricing, discount and segmentation decisions.

---

## Data Sources & Understanding

| Item | Detail |
|---|---|
| Dataset | [Superstore Dataset Final](https://www.kaggle.com/datasets/vivek468/superstore-dataset-final) by `vivek468` on Kaggle |
| Access | Downloaded with `kagglehub` or placed locally at `data/raw/Sample - Superstore.csv`; the CSV is **not redistributed** in this repository |
| Granularity | One row per order line |
| Period | 2014-01-03 to 2017-12-30 |
| Raw size | 9,994 rows × 21 columns (`cp1252` encoding) |
| Clean size | 9,993 rows after removing 1 true business duplicate |
| Scope | 793 customers, 5,009 distinct orders, 1,862 distinct products, 4 regions |
| Money | Sales, profit and discounts in USD; `discount` is a fraction between 0 and 1 |

**Raw variables**

| Column | Meaning |
|---|---|
| `Row ID` | Unique row surrogate (not a business key) |
| `Order ID`, `Order Date`, `Ship Date`, `Ship Mode` | Order identity, dates and shipping method |
| `Customer ID`, `Customer Name`, `Segment` | Customer identity and commercial segment (Consumer, Corporate, Home Office) |
| `Country`, `City`, `State`, `Postal Code`, `Region` | Shipping geography (order-level attribute) |
| `Product ID`, `Category`, `Sub-Category`, `Product Name` | Product hierarchy |
| `Sales`, `Quantity`, `Discount`, `Profit` | Line-level commercial measures |

**Data quality assessment**

- **Duplicate removed:** `Row ID` is a unique surrogate, so deduplication used every column *except* `Row ID`. This removed one real duplicate (`Row ID` 3406/3407), taking the dataset from 9,994 to 9,993 lines.
- **Postal codes** are stored as 5-digit text (`"06824"`, not `6824`) to preserve leading zeros.
- **Product names:** 32 `product_id` values had more than one spelling across 337 rows; `product_id` is the authoritative key and a canonical name plus `name_variants` are exported for audit.
- **Customer region is not stable:** a customer can order from several regions. The customer dimension exposes `primary_region` (mode), `last_region` and `region_count` instead of hiding the conflict.
- **Negative profit is valid** and is preserved, never removed or imputed.
- **Contract validations:** required columns, valid dates (`ship_date >= order_date`), non-negative sales, positive integer quantities, discounts in `[0, 1]`, no nulls in critical fields, and consistency of order/customer/product keys.
- **Precision note:** 301 products have strictly negative profit; 299 have material loss below −US$0.01 (the difference is two products with floating-point noise of a few billionths of a dollar).

---

## Analytical Methodology

```text
Raw CSV (KaggleHub or local copy)
        │
        ▼
ingest ─► etl (normalisation, contract validation, deduplication, dimensions)
        │
        ├─► metrics        commercial aggregates, discount analysis, OLS models
        ├─► rfm            customer RFM, high-value threshold, profit per customer
        └─► segmentation   log1p + scaling, K-Means (k=2..8), PCA, bootstrap stability
        │
        ▼
reporting  metrics.json · executive_summary.md · metrics.md · run_manifest.json
        │
        ├─► reports/figures/*.png
        └─► data/final/*.csv + segmentation.joblib
                │
                ▼
        Power BI report (star schema over line-level facts + dimensions)
```

**Python pipeline (`src/superstore/`).** All reusable logic lives in an installable package; notebooks are narrative and review layers that import it. Every run records the source SHA-256, package versions, Git commit and output hashes in `reports/run_manifest.json` and `reports/metrics.json`.

**Commercial analytics.** Aggregated margin is always `total profit / total sales` (never the average of line margins). Orders and customers use distinct counts. Profitability is analysed by month, region, customer segment, category, subcategory and product.

**Customer analytics (RFM).** One row per customer: recency = days since last order to an explicit reference date (`2017-12-31` in the published run); frequency = distinct `order_id` count; monetary = cumulative sales. Profit is kept as a separate dimension. "High value" is the top quartile of monetary value (P75 = US$3,785.28), recalculated on each run.

**Segmentation.** RFM variables are transformed with `log1p`, standardised, and clustered with K-Means (`n_init=20`, fixed seed) for `k = 2..8`. Solutions are compared by inertia, silhouette score and bootstrap stability (adjusted Rand index, ARI). The selected `k` maximises silhouette, breaking ties by stability and simplicity. Two PCA components are used for visualisation; scaler, K-Means and PCA are persisted for scoring.

**Discount analysis.** Spearman correlation between discount and line profit, plus two OLS models with standard errors clustered by `order_id`: a main model (`profit ~ discount + region + category + order_year`) that excludes `sales` because sales may mediate the relationship, and a sensitivity model that adds `sales`. These are observational associations, not causal effects.

**Business Intelligence.** The Power BI project in `power_bi/` reuses the star schema (fact at order-line grain, product/customer/date dimensions, plus disconnected evidence tables). Measures are created in DAX and reconciled against `reports/metrics.json` by a validation script (52/52 checks passing on the published baseline).

---

## Key Findings & Business Insights

### Executive highlights

| KPI | Result |
|---|---:|
| Total sales | US$ 2,296,919.49 |
| Total profit | US$ 286,409.08 |
| Aggregated margin | 12.47% |
| Distinct orders / customers | 5,009 / 793 |
| Order lines analysed | 9,993 |
| 2017 vs 2016 sales | +20.36% |
| 2017 vs 2016 profit | +14.24% |
| 2017 vs 2016 margin | −0.68 pp |

### 1. Growth is real, but margin is thinning

**What the data shows:** After a dip in 2015, sales reached US$733,215 in 2017 (+20.36% vs 2016). Profit also grew (+14.24%) but slower than sales, and aggregated margin fell from 13.43% in 2016 to 12.74% in 2017. Several months closed with negative profit (for example July 2014, January 2015).

**Why it matters:** Revenue growth is masking margin erosion. Incentives tied only to sales would reward the wrong behaviour.

**Business implication:** Management should track profit and margin alongside sales in every commercial review, and investigate the discount and product mix behind high-revenue, low-margin months.

![Regional performance](docs/images/executive-summary/regional-performance.png)

*West leads both sales and profit; Central has the lowest regional margin.*

### 2. Regional performance is uneven

| Region | Sales | Profit | Margin |
|---|---:|---:|---:|
| West | US$ 725,457.82 | US$ 108,418.45 | 14.94% |
| East | US$ 678,499.87 | US$ 91,534.84 | 13.49% |
| South | US$ 391,721.91 | US$ 46,749.43 | 11.93% |
| Central | US$ 501,239.89 | US$ 39,706.36 | **7.92%** |

**Business implication:** Central sells more than South but earns less margin than any other region. Review its mix, discounting and commercial terms before treating it as a growth priority; this is a lead for validation, not proof of cause.

### 3. Furniture sells a third of revenue but delivers almost no margin

| Category | Sales | Profit | Margin |
|---|---:|---:|---:|
| Technology | US$ 836,154.03 | US$ 145,454.95 | 17.40% |
| Office Supplies | US$ 719,047.03 | US$ 122,490.80 | 17.04% |
| Furniture | US$ 741,718.42 | US$ 18,463.33 | **2.49%** |

![Subcategory profit extremes](docs/images/analysis/subcategory-profit-extremes.png)

*The best subcategories are concentrated in Technology and Office Supplies; the worst are concentrated in Furniture.*

At subcategory level, **Tables** loses US$17,725.48 on US$206,965.53 of sales (−8.56% margin), followed by Bookcases (−US$3,472.56) and Supplies (−US$1,189.10). The strongest contributors are Copiers (US$55,617.82, 37.20% margin), Phones (US$44,515.73) and Accessories (US$41,936.64).

**Business implication:** Furniture — especially Tables — is a clear candidate for a price, cost and discount review. Separating sales from profit is essential here: Tables is a top seller and a loss-maker at the same time.

### 4. A quarter of customers concentrate most of the value — and some are unprofitable

- **199 high-value customers (25.09%)** generate **55.12% of sales** and **65.59% of profit**.
- High-value customers buy more often (7.89 vs 5.79 orders on average) and average US$6,362.66 in sales vs US$1,735.27 for the rest.
- **155 customers (19.55%)** have negative cumulative profit; **26 of them are in the high-value quartile**.

![Customer sales vs profit](docs/images/analysis/customer-sales-vs-profit.png)

*Revenue and profit diverge for some customers: high sales do not guarantee positive profit.*

**Business implication:** Value-based retention should consider profit as well as sales. Before assigning incentives to top-revenue accounts, check their profit; retention and pricing actions for unprofitable high-revenue customers may need a different approach.

### 5. Two stable customer profiles emerge from RFM

K-Means selected **k = 2** (silhouette 0.350, bootstrap ARI 0.917), and two PCA components explain **87.50%** of variance.

| Profile | Customers | Avg. recency | Avg. frequency | Avg. sales | Sales share | Profit share | Margin |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cluster 0 — lower activity, older | 284 (35.81%) | 272.1 days | 4.01 | US$ 1,184.47 | 14.65% | 11.59% | 9.87% |
| Cluster 1 — active, higher value | 509 (64.19%) | 78.4 days | 7.61 | US$ 3,851.73 | 85.35% | 88.41% | 12.91% |

![Cluster profiles](docs/images/analysis/cluster-profiles.png)

*Cluster 1 concentrates most customers, sales and profit, with a slightly higher aggregate margin.*

**Why it matters:** The business has a large, active core and a smaller, older group that buys less often. **Business implication:** protect and grow the active core, and design reactivation or low-cost retention tests for the older group. Clusters are descriptive statistical profiles, not churn predictions or permanent segments.

### 6. Higher discounts are strongly associated with lower profit

| Discount band | Lines | Sales | Profit | Margin |
|---|---:|---:|---:|---:|
| 0–5% | 4,798 | US$ 1,087,908.47 | US$ 320,987.60 | 29.51% |
| 5–10% | 94 | US$ 54,369.35 | US$ 9,029.18 | 16.61% |
| 10–20% | 3,709 | US$ 792,152.89 | US$ 91,756.30 | 11.58% |
| 20–30% | 226 | US$ 102,945.28 | −US$ 10,357.22 | −10.06% |
| 30–40% | 233 | US$ 130,911.24 | −US$ 25,448.19 | −19.44% |
| 40–100% | 933 | US$ 128,632.25 | −US$ 99,558.59 | −77.40% |

![Discounts and profit](docs/images/analysis/discounts-and-profit.png)

*Lines with deeper discounts are associated with lower and frequently negative profit.*

- Spearman correlation between discount and line profit: **ρ = −0.543** (p reported as `< 1e-300`, numerical underflow limit).
- Main OLS model: each additional unit of discount (1.00 = 100 percentage points) is associated with **−US$249.67** profit per line (95% CI −US$284.52 to −US$214.82; clustered SE; R² = 0.057). Equivalent to about **−US$2.50 per percentage point** of discount.
- Sensitivity model including `sales`: −US$236.74 per unit of discount (R² = 0.280).

**Business implication:** Discounting above 20% is a red flag for margin. This is an **association, not a causal effect**: product mix, region, timing, quantity and demand composition can confound it. Use it to prioritise a controlled discount policy review and scenario analysis, not to claim that removing discounts will mechanically recover the stated profit.

---

## Business Recommendations & Next Steps

**Recommendations supported by the current evidence**

1. **Review Furniture, starting with Tables.** Audit cost, price and discount conditions for the subcategories with negative accumulated profit before changing commercial policy.
2. **Add profit and margin gates to discount approvals.** Discounts above 20% coincide with negative aggregate margins in this dataset; require profitability checks and test lower-discount alternatives.
3. **Segment retention actions by value *and* profitability.** Track profit per customer alongside sales and frequency; avoid treating the older cluster as churn without a churn label.
4. **Prioritise the active core while testing reactivation.** The 509-customer active cluster generates 85.35% of sales; the 284-customer older cluster is a candidate for targeted, low-cost reactivation experiments.
5. **Investigate Central's low margin.** Compare its product mix, discount intensity and shipping profile against West before setting regional targets.
6. **Keep the analytical baseline reproducible.** Re-run the pipeline when the period changes and revalidate segmentation, the high-value threshold and the Power BI reconciliation.

**Opportunities that still require validation**

- Causal measurement of discount elasticity through controlled experiments or quasi-experimental designs.
- Customer lifetime value, churn and profitability forecasting — not possible with a binary churn label from this historical snapshot alone.
- Enriching the data with cost breakdowns, marketing spend, returns and channel information to explain *why* margin differs.
- Publishing the Power BI report to Power BI Service with a governed refresh path (currently the model reads local CSV files).

---

## Limitations & Considerations

- **Observational, historical analysis:** the dataset covers 2014–2017 only; findings describe that period and do not prove causality.
- **Discount analysis is associational:** unobserved product, region, timing and demand factors may explain part of the relationship with profit. The main model's R² of 0.057 shows most profit variation is explained by other factors.
- **Recency depends on a reference date:** the published run uses 2017-12-31; a different date changes recency and segmentation.
- **No churn label:** the dataset does not identify customers who have stopped buying permanently, so clusters cannot be called churn segments.
- **Clusters are descriptive:** k = 2 is the best trade-off by silhouette among k = 2..8; the silhouette (0.350) indicates moderate separation. Labels are not permanent business segments.
- **Customer region is ambiguous:** region is order-level; the customer dimension exposes both primary and last region so consumers must document the rule they use.
- **Source data gaps:** no cost structure, marketing spend, returns, competition or external market variables.
- **Floating-point noise:** two products show tiny negative profit near zero; material-loss reporting uses a −US$0.01 threshold.
- **Power BI data path:** the semantic model reads local CSV files through the `RutaDatos` parameter; a clean clone must run the pipeline before refreshing.

---

## Power BI Report

The implemented report is the Power BI project at [`power_bi/SuperStoreCustomer.pbip`](power_bi/SuperStoreCustomer.pbip), documented in [`power_bi/README.md`](power_bi/README.md).

- **Pages:** Resumen ejecutivo · Rentabilidad comercial · Clientes y Valor · Operaciones y Descuento · Detalle de cliente (hidden customer detail page).
- **Verified filters:** year, month, customer region, shipping mode and category where applicable; page-specific KPI selectors and navigation/bookmarks.
- **Model validation:** 52/52 checks pass against `reports/metrics.json`; totals reconcile exactly (sales US$2,296,919.49; profit US$286,409.08; margin 12.4693%; 5,009 orders; 793 customers; 9,993 lines).
- **Published link:** none exists in the repository; no Power BI Service URL is claimed.

The screenshots below are actual captures of the report (`Last updated: 11 Dec 2026, 05:35 PM`) stored in [`power_bi/images/`](power_bi/images/). No mock-ups were created; the hidden customer-detail page has no screenshot yet.

### Page 1 — Executive summary: sales and performance

![Power BI executive summary page](power_bi/images/1-ResumenEjecutivo-VentasYRendimiento.png)

*Executive KPIs, monthly trend, net profit by segment/category, revenue-to-profit bridge, top states and subcategory sales.*

**What stakeholders see:** US$ 2.3M sales, US$ 286K net profit, 12.5% global margin, 5,009 shipments (distinct orders, labelled «Total envíos») and 37,871 units. The profit bridge makes the margin erosion visible: from US$ 2.3M revenue, ~US$ 1.7M is cost of sales and ~US$ 0.3M is discounts, leaving ~US$ 0.3M net profit. Technology contributes US$ 145K (51%) of profit and Office Supplies US$ 122K (43%), while Furniture contributes only US$ 18K (6%).

**How to use it:** start here for the executive view. Use **Select Año / Select Mes** to isolate periods, **Modo envío** and **Select Region** to compare contexts, **Select KPI** to change the trend metric and **Top5 / Bottom5** to switch the state ranking. Top navigation buttons and bookmarks move across pages; **Reset** clears filters.

**Business takeaway:** revenue growth is not translating into proportional margin; discounts and the Furniture mix are material drivers to review.

### Page 2 — Commercial profitability

![Power BI commercial profitability page](power_bi/images/2-RentabilidadComercial.png)

*Gross profit, discounts, net profit and margin; profitable vs loss-making subcategories; margin by segment and category; state-level margin table.*

**What stakeholders see:** US$ 609K gross profit, US$ 322K discounts and US$ 286K net profit (12.5% margin). **299 products lose money** and **52.6% of sales are discounted**. Tables (US$ 0.21M sold), Bookcases (US$ 0.11M) and Supplies (US$ 0.05M) show losses, while Technology (17.4%) and Office Supplies (17.0%) protect margin; Furniture stands at **2.5%**. State-level margins range from 36.3% in Delaware to −20.3% in Colorado, giving a prioritized list for review.

**How to use it:** filter by **Product Category**, **Region**, **Modo envío**, **Año** and **Mes**, switch the main metric with **Select KPI**, and scroll/filter the state table. Compare green (profitable) and red (loss-making) subcategories to spot products that sell heavily without generating margin.

**Business takeaway:** commercial teams can target Furniture — especially Tables and Bookcases — and negative-margin states with pricing, cost and discount reviews before setting growth targets.

### Page 3 — Customers and value

![Power BI customers and value page](power_bi/images/3-ClientesYValor.png)

*High-value customer KPIs, top premium customers, profitable vs unprofitable customers, high-value vs rest comparison and sales by RFM segment.*

**What stakeholders see:** **199 high-value customers (25.1%)** generate **55.1% of sales** and **65.6% of profit**, with 14.8% margin vs 9.6% for the rest. **155 customers (19.6%) are unprofitable**; the top premium list includes profitable clients and red flags (e.g., Sean Miller US$ 25K and Becky Martin US$ 12K). Average customer recency is 147.8 days in the RFM snapshot. The RFM treemap distributes sales across Champions (US$ 455K), At Risk (US$ 429K), Potential Loyalists (US$ 427K) and other segments.

**How to use it:** filter by **Product Category**, **Region**, **Modo envío**, **Año** and **Mes**; use the clients **Select KPI** to switch metrics; compare the *Alto valor vs resto* table and RFM treemap to design retention or reactivation campaigns; select a customer to open the hidden detail page.

**Business takeaway:** retention and account actions should consider profit as well as revenue — protect profitable high-value customers and review pricing/commercial terms for high-revenue, negative-profit accounts.

### Page 4 — Operations and discounts

![Power BI operations and discounts page](power_bi/images/4-OperacionesYDescuentos.png)

*Shipping volume, average delivery time, weighted discount, sales with discount, margin with vs without discount, executive insights, delivery time by mode, discount impact and regional logistics table.*

**What stakeholders see:** 5,009 shipments, 4 days average delivery time, 14.0% weighted average discount and 52.6% of sales discounted. **Margin with discount is −2.9% vs 29.5% without discount — a 32.4 percentage-point gap.** Deep discount bands are loss-making: 20–30% → −10.1%, 30–40% → −19.4%, 40–100% → −77.4%. Each additional percentage point of discount is associated with **−US$ 2.50 profit per line** (95% CI −US$ 2.85 to −US$ 2.15; p < 0.001), an observational association rather than a causal effect. Standard Class carries ~60% of shipments at 5.0 days average; First Class (2.2 days) and Second Class (3.2 days) are faster.

**How to use it:** filter by **Año**, **Mes**, **Region** and **Modo envío**; change **Select KPI** to inspect delivery time or other metrics; read the *Insights Ejecutivos* panel as the interpreted summary; cross-check regional logistics performance with the discount-to-margin gap.

**Business takeaway:** management should review discount approvals above 20% with a margin gate and validate any policy change through controlled tests rather than assuming causal gains.

Full page-by-page documentation, filter definitions and QA evidence are in [`power_bi/README.md`](power_bi/README.md).

---

## Repository Structure

```text
superstore-customer-intelligence/
├── data/
│   ├── raw/                  # source CSV (gitignored)
│   ├── processed/            # clean line-level dataset (gitignored)
│   └── final/                # analytical tables and model artifact (gitignored)
├── src/superstore/           # installable Python package (ETL, metrics, RFM, segmentation)
├── notebooks/                # review notebooks 01–04 with rendered outputs
├── reports/                  # generated reports, metrics, technical documentation
├── power_bi/                 # Power BI project (.pbip), semantic model, report, QA scripts
│   └── images/               # screenshots of the 4 report pages
├── dashboard/                # original data contract/specification for the dashboard
├── docs/images/              # documentation figures (copied from pipeline outputs)
├── tests/                    # pytest suite (58 tests)
├── .github/workflows/ci.yml  # lint, format, CLI check and coverage on Python 3.11–3.13
├── README.md
├── CHANGELOG.md
├── NOTICE.md
└── pyproject.toml
```

**Outputs generated by the pipeline**

| Path | Content |
|---|---|
| `data/processed/superstore_clean.csv` | Clean, deduplicated order-line detail |
| `data/final/resumen_calidad.csv` | ETL quality indicators |
| `data/final/product_dim.csv`, `customer_dim.csv` | Product and customer dimensions with documented rules |
| `data/final/*.csv` | Commercial aggregates, RFM, clusters, discount analysis and models |
| `data/final/models/segmentation.joblib` | Fitted scaler, K-Means and PCA for scoring |
| `reports/metrics.json` | Complete metrics from the last run (source of truth) |
| `reports/executive_summary.md`, `metrics.md` | Generated executive narrative and compact metrics table |
| `reports/run_manifest.json` | Hashes, versions, commit and traceability |
| `reports/figures/*.png` | Generated figures (gitignored; selected copies live in `docs/images/`) |

---

## How to Run the Project

Requires **Python 3.11+**.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

`requirements.txt` installs the package in editable mode with development dependencies pinned by `constraints.txt`.

**Run the complete analytical pipeline**

```bash
python -m superstore.pipeline
```

If `data/raw/Sample - Superstore.csv` exists it is reused; otherwise the dataset is downloaded with KaggleHub. Useful options:

```bash
python -m superstore.pipeline --offline
python -m superstore.pipeline --skip-figures
python -m superstore.pipeline --reference-date 2017-12-31
python -m superstore.pipeline --k-min 2 --k-max 8
python -m superstore.pipeline --help
```

The console command `superstore-pipeline` is also available after editable installation.

**Notebooks** (run in order from the repository root; see [`notebooks/README.md`](notebooks/README.md) and [`notebooks/guia.md`](notebooks/guia.md)):

```bash
jupyter nbconvert --to notebook --execute --inplace notebooks/01_data_quality.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/02_exploratory_analysis.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/03_customer_analytics.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/04_customer_segmentation.ipynb
```

**Power BI**

1. Run the Python pipeline so `data/processed/` and `data/final/` are populated.
2. Open `power_bi/SuperStoreCustomer.pbip` in Power BI Desktop; update the `RutaDatos` parameter if the project moved.
3. Refresh (`Inicio` → `Actualizar`) and validate with:

```bash
python power_bi/scripts/validate_model.py
```

**Quality checks**

```bash
pytest
ruff check src tests notebooks
ruff format --check src tests notebooks
```

The CI workflow runs lint, format, the CLI help check and coverage (minimum 80%) on Python 3.11–3.13 using a synthetic dataset and `--offline` mode; it never downloads Kaggle data.

---

## Documentation

- [Python package — `src/superstore/`](src/superstore/README.md)
- [Notebooks guide](notebooks/README.md) · [Spanish detailed guide](notebooks/guia.md)
- [Tests](tests/README.md)
- [Power BI report](power_bi/README.md) · [Semantic model](power_bi/docs/model.md) · [DAX library](power_bi/docs/dax-library.md) · [Data QA](power_bi/docs/qa.md) · [DAX QA](power_bi/docs/qa-dax.md)
- [Technical documentation](reports/technical_documentation.md)
- [Executive summary (generated)](reports/executive_summary.md) · [Metrics (generated)](reports/metrics.md) · [Raw metrics JSON](reports/metrics.json)
- [Dashboard data contract (original specification)](dashboard/README.md)
- [Changelog](CHANGELOG.md) · [Data attribution](NOTICE.md)

---

## Technologies Used

- **Python:** pandas, NumPy, SciPy, statsmodels, scikit-learn, joblib, matplotlib, Seaborn, KaggleHub
- **Jupyter Notebook:** analytical narrative with rendered outputs
- **Power BI:** PBIP project, semantic model (TMDL), DAX measures, custom theme, bookmarks and drills
- **Quality & reproducibility:** pytest, pytest-cov, ruff, pre-commit, GitHub Actions, SHA-256 run manifests

---

## Future Improvements

- Add controlled experiments or quasi-experimental designs to estimate discount effects causally.
- Extend the model with cost, returns, marketing spend and channel data.
- Add churn/CLV modelling once a suitable longitudinal customer definition exists.
- Publish the Power BI report to Power BI Service with a governed refresh path.
- Capture the hidden customer-detail page and the semantic model diagram in `power_bi/images/` once available.

---

## Key Takeaways

- **Sales growth alone is not success:** the superstore grew 20.36% in sales in 2017 but lost 0.68 pp of margin, and Furniture generated only 2.49% margin on a third of revenue.
- **Profit must be managed at product and customer level:** Tables loses money while selling heavily, and 26 high-value customers have negative cumulative profit.
- **Customer value is concentrated:** a quarter of customers generate 55.12% of sales and 65.59% of profit; two stable RFM clusters separate an active core from a smaller, older group.
- **Deep discounts correlate with losses:** discounts of 20% or more coincide with negative aggregate margins, though causality is not established.
- **The analytical baseline is auditable and reproducible:** a validated pipeline, 58 passing tests, notebooks with rendered outputs and a Power BI model reconciled 52/52 against the pipeline metrics.

---

## Attribution

Dataset: [Superstore Dataset Final](https://www.kaggle.com/datasets/vivek468/superstore-dataset-final) by `vivek468` on Kaggle. The repository does not redistribute the source CSV. See [`NOTICE.md`](NOTICE.md) for data attribution and usage notes.
