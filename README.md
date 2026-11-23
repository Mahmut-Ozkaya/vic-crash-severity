# What makes a Victorian road crash serious?

**SQL + machine learning on 10+ years of open government crash data.** Which conditions make an injury crash more likely to be fatal or seriously injuring?

> **Status: work in progress.** The pipeline is built; analysis and write-up are underway. Delete this line when you finish. Sections marked `TODO` are for you to fill in from your own results.

---

## Key findings

<!-- TODO: 3-5 findings, each with a number. Specific beats vague. Format:
**Finding in plain English.** One sentence of evidence with the number. One sentence on why it matters. -->

1. **TODO.** e.g. *Crashes in 100 km/h zones are about N times as likely to be fatal or serious as crashes in 50 km/h zones (X% vs Y%).*
2. **TODO.**
3. **TODO.**

<!-- TODO: add your best 1-2 figures, e.g.
![Severity by speed zone](reports/figures/eda_speed_zone.png) -->

## Model results

Trained on crashes up to 2020, decision threshold tuned on 2021–22, evaluated on 2023 onwards (a temporal split: the model is always tested on years it has never seen).

<!-- TODO: paste the table from reports/model_results_pre_crash.md -->

| model | ROC-AUC | PR-AUC | recall | precision |
|---|---:|---:|---:|---:|
| baseline (base rate) | 0.500 | TODO | TODO | TODO |
| logistic regression | TODO | TODO | TODO | TODO |
| gradient boosting | TODO | TODO | TODO | TODO |

<!-- TODO: one or two sentences interpreting the results. Compare PR-AUC to the base rate. -->

## Dashboard

<!-- TODO: screenshot of the Streamlit (or Power BI / Tableau) dashboard, and a link if published. -->

## Data

[Victoria Road Crash Data](https://opendata.transport.vic.gov.au/dataset/victoria-road-crash-data) from the Department of Transport and Planning: every crash reported to Victoria Police that resulted in injury, from 2012 onwards, published monthly with a lag of about 7 months. Licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Tables used: `accident` (one row per crash), `person`, `vehicle`, `node` (location), `road_surface_cond`, `atmospheric_cond`. The exact snapshot analysed is recorded in `data/raw/MANIFEST.json` (download date and SHA-256 of each file).

<!-- TODO: add the data-quality numbers from sql/analysis/08_data_quality.sql:
rows loaded, duplicates removed, rows dropped and why. -->

## Approach

1. **Load and clean in SQL (DuckDB).** Raw CSVs are loaded as text, then typed and cleaned in version-controlled SQL (`sql/build/`), so every cleaning decision is visible. Coded fields are decoded with lookup tables taken from the official data dictionary. People, vehicles and conditions are aggregated to one row per crash.
2. **Explore** (`notebooks/01_explore.ipynb`): severity over time, by hour and weekday, speed zone (with 95% Wilson confidence intervals), light, surface, road user and location, plus a confounding check (darkness vs speed band).
3. **Model** (`src/crashrisk/`):
   - **Target:** fatal or serious injury (SEVERITY 1–2) vs other injury (SEVERITY 3). The published data covers injury crashes only (the handful of non-injury rows are dropped).
   - **Features:** only conditions present before or at the moment of the crash (speed limit, light, road layout, weather, who and what was involved). Outcome columns are blocked by an automated leakage test.
   - **Models:** base-rate baseline, logistic regression (interpretable odds ratios) and gradient boosting (HistGradientBoosting).
   - **Evaluation:** temporal split; ROC-AUC, PR-AUC, Brier score and calibration; decision threshold chosen on validation data only; permutation importance; subgroup checks (urban vs rural, time of day).
4. **Dashboard** (`dashboard/app.py`): interactive Streamlit app; CSV extracts for Power BI or Tableau via `crashrisk export`.

## Reproduce

Requires Python 3.10+.

```bash
git clone https://github.com/<your-username>/vic-crash-severity.git
cd vic-crash-severity
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[notebooks,dashboard,dev]"

crashrisk demo                     # optional: whole pipeline on synthetic data (~10 s)
crashrisk download                 # real data: 6 CSVs, ~172 MB
crashrisk build-db                 # load + clean into data/processed/crashes.duckdb
crashrisk train --all-feature-sets # models, metrics and figures into reports/
crashrisk export                   # CSVs for Power BI / Tableau

jupyter lab notebooks/             # exploration and model analysis
streamlit run dashboard/app.py     # dashboard
pytest                             # 20 tests, run on synthetic data
```

`crashrisk query` lists the saved SQL analyses; `crashrisk query 03` runs one.

## Project structure

```
├── sql/
│   ├── build/            # 00 lookups → 01 clean tables → 02 model table
│   └── analysis/         # one EDA query per file (also exported for BI tools)
├── src/crashrisk/
│   ├── config.py         # paths, data URLs, feature sets, split years, leakage list
│   ├── download.py       # download + MANIFEST.json (provenance)
│   ├── db.py             # schema check, load raw CSVs, run build SQL
│   ├── features.py       # feature matrices + temporal split + leakage guard
│   ├── models.py         # baseline, logistic regression, gradient boosting
│   ├── evaluate.py       # metrics, threshold choice, figures
│   ├── train.py          # train → evaluate → save reports
│   ├── query.py          # run/export SQL analyses
│   ├── fake_data.py      # synthetic data with the real schema (tests/demo only)
│   └── cli.py            # `crashrisk` command
├── notebooks/            # 01 explore, 02 model analysis
├── dashboard/            # Streamlit app + Power BI guide
├── reports/              # generated metrics/figures + findings.md (your write-up)
├── tests/                # pytest suite (runs in CI on every push)
└── data/                 # raw/processed data (git-ignored)
```

## Limitations

<!-- TODO: your 3-5 most important limitations, e.g. police-reported crashes only;
no exposure data (traffic volume), so this models severity GIVEN a crash, not crash risk;
possible recording bias in restraint use; temporal drift (COVID years). -->

## Next steps

<!-- TODO: e.g. join ABS population by LGA for per-capita rates; add traffic-signal
volume data; SHAP explanations; recall-targeted threshold for a screening use case. -->

---

Code: MIT licence. Data: © State of Victoria (Department of Transport and Planning), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
