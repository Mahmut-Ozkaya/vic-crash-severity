# What makes a Victorian road crash serious?

**[Live dashboard](https://vic-crash-severity.streamlit.app)** · [Full findings](reports/findings.md) · [Tools](#tools)

**SQL + machine learning on 10+ years of open government crash data.** Which conditions make an injury crash more likely to be fatal or seriously injuring?

---

## Key findings

"Serious" means fatal or serious injury. Figures cover 2012–2025 and show associations, not causes.

1. **Higher speed zones have more serious crashes.** Half of injury crashes in 100 km/h zones were fatal or serious (50.2%), compared with about a third in 50 km/h zones (34.8%). This supports lowering limits where possible and enforcing the ones already there.
2. **Road type matters as well as speed.** In 100 km/h zones, 40.3% of freeway crashes were serious, compared with 53.5% on other roads. Better road infrastructure may keep drivers safer even at the same limit.
3. **Motorcycle crashes are much more often serious.** 49.0% of crashes involving a motorcycle were serious, compared with 35.6% of the rest, and it was the model's strongest predictor. This makes a case for campaigns on how dangerous motorcycle crashes are.
4. **Late-night crashes are more often serious.** 48.9% of crashes between midnight and 6am were serious, compared with 35–40% at other times, and the gap holds in low, medium and high speed zones. More late-night public transport could give people an alternative to driving. The data can't show whether alcohol, fatigue or something else is behind it.
5. **The 2017–18 jump in severity is probably not more danger.** The serious share rose from 38.5% in 2016 to 45.1% in 2018, but the number of serious crashes fell slightly (6,072 to 5,760). Minor crashes fell much more (9,707 to 7,005), and the drop was far bigger where police didn't attend the scene (43%) than where they did (19%). This suggests a change in how crashes were recorded, possibly a policy change, rather than more dangerous roads.

![Severity by speed zone](reports/figures/eda_speed_zone.png)

## Model results

Trained on crashes up to 2020, decision threshold tuned on 2021–22, evaluated on 2023 onwards (a temporal split: the model is always tested on years it has never seen).

What the scores mean:

- **ROC-AUC** (area under the receiver operating characteristic curve): the chance that the model ranks a random serious crash above a random minor one. 0.5 is guessing.
- **PR-AUC** (area under the precision-recall curve): how well it finds serious crashes without too many false alarms. Guessing scores the base rate, 0.346.
- **Recall:** the share of serious crashes it catches. **Precision:** the share of flagged crashes that really were serious.

| model | ROC-AUC | PR-AUC | recall | precision |
|---|---:|---:|---:|---:|
| baseline (base rate) | 0.500 | 0.346 | 1.000 | 0.346 |
| logistic regression | 0.664 | 0.504 | 0.851 | 0.397 |
| gradient boosting | 0.684 | 0.527 | 0.821 | 0.423 |

Gradient boosting did best, with a PR-AUC of 0.527 against a base rate of 0.346. At the chosen threshold it catches 82% of serious crashes, but only 42% of the crashes it flags turn out to be serious.

## Dashboard

**[Open the live dashboard](https://vic-crash-severity.streamlit.app)**

[![Recording of the dashboard being filtered. Click to open the live version.](reports/figures/dashboard.gif)](https://vic-crash-severity.streamlit.app)

*Click the recording to use the dashboard yourself.* It has three tabs: explore the crashes, read the full findings, and see the tools used. It runs from a small extract in this repo (`dashboard/crashes.parquet`), so it works without downloading the raw data.

More detail: [full findings](reports/findings.md) · [data exploration](notebooks/01_explore.ipynb) · [model analysis](notebooks/02_model.ipynb)

## Data

[Victoria Road Crash Data](https://opendata.transport.vic.gov.au/dataset/victoria-road-crash-data) from the Department of Transport and Planning: every crash reported to Victoria Police that resulted in injury, from 2012 onwards, published monthly with a lag of about 7 months. Licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Tables used: `accident` (one row per crash), `person`, `vehicle`, `node` (location), `road_surface_cond`, `atmospheric_cond`. The exact snapshot analysed is recorded in `data/raw/MANIFEST.json` (download date and SHA-256 of each file).

Data quality (from `sql/analysis/08_data_quality.sql`):

- 202,297 crashes loaded, with no duplicates. 4 non-injury crashes were dropped, leaving 202,293.
- 200,093 crashes had more than one location row, so one was kept for each. Where the area type disagreed (3,148 crashes), the more urban one was used.
- 7.5% of crashes have no usable speed limit. They are kept, and the models handle the gap.
- Seatbelt or helmet use is not known for 130,820 people.

## Approach

1. **Load and clean in SQL (DuckDB).** Raw CSVs are loaded as text, then typed and cleaned in version-controlled SQL (`sql/build/`), so every cleaning decision is visible. Coded fields are decoded with lookup tables taken from the official data dictionary. People, vehicles and conditions are aggregated to one row per crash.
2. **Explore** (`notebooks/01_explore.ipynb`): severity over time, by hour and weekday, speed zone (with 95% Wilson confidence intervals), light, surface, road user and location, plus a confounding check (darkness vs speed band).
3. **Model** (`src/crashrisk/`):
   - **Target:** fatal or serious injury (SEVERITY 1–2) vs other injury (SEVERITY 3). The published data covers injury crashes only (the handful of non-injury rows are dropped).
   - **Features:** only conditions present before or at the moment of the crash (speed limit, light, road layout, weather, who and what was involved). Outcome columns are blocked by an automated leakage test.
   - **Models:** base-rate baseline, logistic regression (interpretable odds ratios) and gradient boosting (HistGradientBoosting).
   - **Evaluation:** temporal split; ROC-AUC, PR-AUC, Brier score (average squared error of the probabilities) and calibration; decision threshold chosen on validation data only; permutation importance; subgroup checks (urban vs rural, time of day).
4. **Dashboard** (`dashboard/app.py`): interactive Streamlit app; CSV extracts for Power BI or Tableau via `crashrisk export`.

## Tools

**Data and SQL**

| Tool | What it does here |
|---|---|
| Python | Main language: the pipeline, the models and the dashboard |
| SQL | Cleans the raw data, builds the one-row-per-crash table and answers each analysis question |
| DuckDB | The database. It runs the SQL from a single local file, with no server to set up |
| pandas, NumPy | Handle tables and numbers between the SQL and the models |
| Requests | Downloads the raw files from the government open data site |

**Modelling**

| Tool | What it does here |
|---|---|
| scikit-learn | Prepares the features, trains the baseline, logistic regression and gradient boosting models, and scores them |
| joblib | Saves the trained models so they can be reused |

**Charts and dashboard**

| Tool | What it does here |
|---|---|
| Matplotlib | Charts in the notebooks and reports |
| Streamlit | Turns the Python code into the interactive dashboard, hosted on Streamlit Community Cloud |
| Altair | The interactive charts inside the dashboard |
| Parquet (PyArrow) | A small, fast data file, so the online dashboard works without the full database |

**Working and checking**

| Tool | What it does here |
|---|---|
| Jupyter, VS Code | Notebooks for exploring the data and explaining the results |
| pytest | 20 automated tests, including one that stops the model seeing the answer |
| Git, GitHub | Track every change and share the project |

## Reproduce

Requires Python 3.10+.

```bash
git clone https://github.com/Mahmut-Ozkaya/vic-crash-severity.git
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
│   └── analysis/         # one analysis query per file (also exported for Power BI / Tableau)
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
├── reports/              # generated metrics/figures + findings.md (write-up)
├── tests/                # pytest suite
└── data/                 # raw/processed data (git-ignored)
```

## Limitations

1. **No exposure data.** There are no traffic volumes or kilometres travelled, so this shows how serious crashes are, not how likely they are.
2. **Missing causes.** Alcohol, fatigue and actual travel speed are not in the data used.
3. **Uneven recording.** Seatbelt or helmet use is unknown for about 131,000 people, and light condition is unknown more often in minor crashes (3.7%) than serious ones (1.2%).
4. **Possible change over time.** The 2017–18 drop in minor crashes looks like a recording change (see finding 5), but I found no official explanation. The model was trained on those years.
5. **Associations only.** The model cannot show what causes a crash to be serious.

## Next steps

1. Ask the Department of Transport and Planning whether crash recording changed between 2017 and mid-2019.
2. Add traffic volumes to compare crash risk between areas, not just severity.

---

Code: MIT licence. Data: © State of Victoria (Department of Transport and Planning), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
