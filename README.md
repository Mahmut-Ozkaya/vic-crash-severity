# What makes a Victorian road crash serious?

**SQL + machine learning on 10+ years of open government crash data.** Which conditions make an injury crash more likely to be fatal or seriously injuring?

> **Status: work in progress.** The pipeline is built; analysis and write-up are underway. Delete this line when you finish. Sections marked `TODO` are for you to fill in from your own results.

---

## Key findings

"Serious" means fatal or serious injury. Figures cover 2012–2025 and show associations, not causes.

1. **Higher speed zones have more serious crashes.** Half of injury crashes in 100 km/h zones were fatal or serious (50.2%), compared with about a third in 50 km/h zones (34.8%). This supports lowering limits where possible and enforcing the ones already there.
2. **Road type matters as well as speed.** In 100 km/h zones, 40.3% of freeway crashes were serious, compared with 53.5% on other roads. Better road infrastructure may keep drivers safer even at the same limit.
3. **Motorcycle crashes are much more often serious.** 49.0% of crashes involving a motorcycle were serious, compared with 35.6% of the rest, and it was the model's strongest predictor. This makes a case for campaigns on how dangerous motorcycle crashes are.
4. **Late-night crashes are more often serious.** 48.9% of crashes between midnight and 6am were serious, compared with 35–40% at other times, and the gap holds in low, medium and high speed zones. More late-night public transport could give people an alternative to driving. The data can't show whether alcohol, fatigue or something else is behind it.
5. **The 2017–18 jump in severity is probably not more danger.** The serious share rose from 38.5% in 2016 to 45.1% in 2018, but the number of serious crashes fell slightly (6,072 to 5,760). Other-injury crashes fell much more (9,707 to 7,005), which may mean minor crashes were recorded differently. A rising percentage can mislead without the counts behind it.

![Severity by speed zone](reports/figures/eda_speed_zone.png)

## Model results

Trained on crashes up to 2020, decision threshold tuned on 2021–22, evaluated on 2023 onwards (a temporal split: the model is always tested on years it has never seen).

| model | ROC-AUC | PR-AUC | recall | precision |
|---|---:|---:|---:|---:|
| baseline (base rate) | 0.500 | 0.346 | 1.000 | 0.346 |
| logistic regression | 0.664 | 0.504 | 0.851 | 0.397 |
| gradient boosting | 0.684 | 0.527 | 0.821 | 0.423 |

Gradient boosting did best, with a PR-AUC of 0.527 against a base rate of 0.346. At the chosen threshold it catches 82% of serious crashes, but only 42% of the crashes it flags turn out to be serious.

## Dashboard

![Dashboard](reports/figures/dashboard.png)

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
