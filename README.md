# What makes a Victorian road crash serious?

**[Live dashboard](https://vic-crash-severity.streamlit.app)** · [Full findings](reports/findings.md) · [Tools](#tools)

When a road crash injures someone in Victoria, what makes it more likely to be fatal or serious? In this project we go through more than 10 years of open government crash data to find out, using SQL to clean and explore it and machine learning to see which conditions matter the most.

---

## Key findings

Here "serious" means that at least one person was killed or seriously injured. The figures cover 2012–2025, and they show what tends to go together rather than what causes what.

1. **Higher speed zones have more serious crashes.** If we look at 100 km/h zones, half of the injury crashes were fatal or serious (50.2%), whereas in 50 km/h zones it was about a third (34.8%). So I think it makes sense to lower speed limits where possible, and to keep enforcing the limits we already have.
2. **Road type matters as well as speed.** If we keep the speed limit at 100 km/h and only change the type of road, 40.3% of freeway crashes were serious, compared with 53.5% on other roads. Since the limit is the same, this suggests that better road infrastructure may help keep drivers safer.
3. **Motorcycle crashes are much more often serious.** When a motorcycle was involved, 49.0% of crashes were serious, compared with 35.6% of the rest, and it was also the feature our model relied on the most. So I think there is a good case for a campaign on just how dangerous motorcycle crashes can be.
4. **Late-night crashes are more often serious.** Between midnight and 6am, 48.9% of crashes were serious, compared with 35–40% at other times. This could have just been people driving faster on emptier roads, but the gap is still there when we look at low, medium and high speed zones separately. More public transport late at night could give people an alternative to driving, although our data can't tell us whether alcohol, fatigue or something else is behind it.
5. **The 2017–18 jump in severity is probably not more danger.** The serious share rose from 38.5% in 2016 to 45.1% in 2018, which looks alarming at first. However, the number of serious crashes actually fell slightly (6,072 to 5,760), and it was the minor crashes that fell the most (9,707 to 7,005). If we then split these by whether police attended the scene, minor crashes fell by 43% where they didn't attend and only 19% where they did. To me this indicates a change in how crashes were recorded, maybe a policy change, rather than the roads becoming more dangerous.

![Severity by speed zone](reports/figures/eda_speed_zone.png)

## Model results

If a road authority used this model, it would be used on future crashes, so I wanted to test it in the same way. The model learns from crashes up to 2020, we choose the decision threshold on 2021–22, and then we test it on 2023–2025, which are years it has never seen. If we had mixed the years randomly instead, the model could have been rewarded for picking up quirks of unusual years such as 2017–18 or 2020.

Before we look at the results, this is what the scores mean:

- **ROC-AUC** (area under the receiver operating characteristic curve): the chance that the model ranks a random serious crash above a random minor one. 0.5 is guessing.
- **PR-AUC** (area under the precision-recall curve): how well it finds serious crashes without too many false alarms. Guessing scores the base rate, 0.346.
- **Recall:** the share of serious crashes it catches. **Precision:** the share of flagged crashes that really were serious.

| model | ROC-AUC | PR-AUC | recall | precision |
|---|---:|---:|---:|---:|
| baseline (base rate) | 0.500 | 0.346 | 1.000 | 0.346 |
| logistic regression | 0.664 | 0.504 | 0.851 | 0.397 |
| gradient boosting | 0.684 | 0.527 | 0.821 | 0.423 |

Gradient boosting did the best, with a PR-AUC of 0.527 where guessing would give 0.346, so it is a clear improvement but still far from perfect. At the threshold we chose it catches 82% of the serious crashes, but only 42% of the crashes it flags turn out to be serious. So I would not use it on its own yet, since a lot of effort would go into false alarms.

## Dashboard

**[Open the live dashboard](https://vic-crash-severity.streamlit.app)**

[![Recording of the dashboard being filtered. Click to open the live version.](reports/figures/dashboard.gif)](https://vic-crash-severity.streamlit.app)

If you click the recording, it will open the live dashboard so you can try it yourself. It has three tabs, where you can explore the crashes, read the full findings and see the tools I used. It runs from a small extract in this repo (`dashboard/crashes.parquet`), so there is no need to download the raw data.

More detail: [full findings](reports/findings.md) · [data exploration](notebooks/01_explore.ipynb) · [model analysis](notebooks/02_model.ipynb)

## Data

[Victoria Road Crash Data](https://opendata.transport.vic.gov.au/dataset/victoria-road-crash-data) from the Department of Transport and Planning: every crash reported to Victoria Police that resulted in injury, from 2012 onwards, published monthly with a lag of about 7 months. Licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Tables used: `accident` (one row per crash), `person`, `vehicle`, `node` (location), `road_surface_cond`, `atmospheric_cond`. The exact snapshot analysed is recorded in `data/raw/MANIFEST.json` (download date and SHA-256 of each file).

Data quality (from `sql/analysis/08_data_quality.sql`):

- We start with 202,297 crashes and there are no duplicates. I dropped the 4 crashes where nobody was injured, which leaves us with 202,293.
- 200,093 crashes had more than one location row, so I kept one row for each. If the rows disagreed on the type of area (3,148 crashes), I kept the more urban one.
- 7.5% of crashes have no usable speed limit. I kept these, since the models can handle a missing value and dropping them would lose a lot of data.
- We don't know whether a seatbelt or helmet was worn for 130,820 people.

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

These are the tools I used and what each one does in this project.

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

1. **No exposure data.** We don't know how much traffic each road has or how far people drive, so we can say how serious a crash is likely to be, but not how likely a crash is to happen.
2. **Missing causes.** Alcohol, fatigue and the actual speed of the vehicles aren't in the data I used, so we can't tell which of them is behind a pattern such as the late-night one.
3. **Uneven recording.** Seatbelt or helmet use is unknown for about 131,000 people, and the light condition is unknown more often in minor crashes (3.7%) than in serious ones (1.2%), so less serious crashes may simply have less detail written down.
4. **Possible change over time.** The drop in minor crashes in 2017–18 looks like a recording change (see finding 5), but I couldn't find an official explanation. Since the model was trained on those years, it may have picked up some of this.
5. **Associations only.** We can see what tends to go with serious crashes, but this doesn't tell us what causes them.

## Next steps

1. I would ask the Department of Transport and Planning whether the way crashes are recorded changed between 2017 and mid-2019, since that would settle the question in finding 5.
2. I would add traffic volumes, so that we could compare how likely crashes are in different areas and not only how serious they are.

---

Code: MIT licence. Data: © State of Victoria (Department of Transport and Planning), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
