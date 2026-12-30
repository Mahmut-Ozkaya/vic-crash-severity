# Findings

Percentages are the share of injury crashes that were fatal or serious ("serious"), for 2012–2025 unless stated. They show associations, not causes.

## Data

- Snapshot: downloaded 1 November 2026 (see `data/raw/MANIFEST.json`)
- Injury crashes analysed: 202,293, from 2012 to 2026. Only 228 are from 2026, so yearly comparisons stop at 2025.
- Dropped: 4 non-injury crashes. No duplicate crashes were found.
- Location table: 200,093 crashes had more than one location row, so one was kept for each (the more urban class where they disagreed, 3,148 crashes). 1,294 crashes have no location.
- Fatal or serious: 37.5%

## Exploratory findings

1. **Higher speed zones have more serious crashes.** Half of injury crashes in 100 km/h zones were fatal or serious (50.2%), compared with about a third in 50 km/h zones (34.8%). This supports lowering limits where possible and enforcing the ones already there.
2. **Road type matters as well as speed.** In 100 km/h zones, 40.3% of freeway crashes were serious, compared with 53.5% on other roads. Better road infrastructure may keep drivers safer even at the same limit.
3. **Motorcycle crashes are much more often serious.** 49.0% of crashes involving a motorcycle were serious, compared with 35.6% of the rest, and it was the model's strongest predictor. This makes a case for campaigns on how dangerous motorcycle crashes are.
4. **Late-night crashes are more often serious.** 48.9% of crashes between midnight and 6am were serious, compared with 35–40% at other times, and the gap holds in low, medium and high speed zones. More late-night public transport could give people an alternative to driving. The data can't show whether alcohol, fatigue or something else is behind it.
5. **The 2017–18 jump in severity is probably not more danger.** The serious share rose from 38.5% in 2016 to 45.1% in 2018, but the number of serious crashes fell slightly (6,072 to 5,760). Minor crashes fell much more (9,707 to 7,005), and the drop was far bigger where police didn't attend the scene (43%) than where they did (19%). This suggests a change in how crashes were recorded, possibly a policy change, rather than more dangerous roads.

## Model

- **Best model on validation:** gradient boosting
- **ROC-AUC on the test years:** 0.684. This is the area under the receiver operating characteristic curve: the chance that the model ranks a random serious crash above a random minor one. 0.5 is guessing.
- **PR-AUC on the test years:** 0.527. This is the area under the precision-recall curve: how well the model finds serious crashes without too many false alarms. Guessing scores 0.346.
- **Top drivers (permutation importance):** motorcycle involved (0.051), number of vehicles in the crash (0.038), speed zone (0.038), older driver involved (0.020)
- **Effect of adding crash-type features:** a small gain, to 0.700 ROC-AUC and 0.546 PR-AUC. Crash type is only known after the crash, so the pre-crash model is the main one.
- **My improvement and whether it helped:** I added road class. It made no real difference to the score (PR-AUC 0.527, against 0.527–0.529 in runs without it), but it led to finding 2 and helps explain why severity dips at 110 km/h: 86% of those crashes are on freeways.
- **Where the model is weaker:** Melbourne CBD (ROC-AUC 0.603, only 488 crashes) and late at night (0.657), against 0.684 overall

## Limitations

1. **No exposure data.** There are no traffic volumes or kilometres travelled, so this shows how serious crashes are, not how likely they are.
2. **Missing causes.** Alcohol, fatigue and actual travel speed are not in the data used.
3. **Uneven recording.** Seatbelt or helmet use is unknown for about 131,000 people, and light condition is unknown more often in minor crashes (3.7%) than serious ones (1.2%).
4. **Possible change over time.** The 2017–18 drop in minor crashes looks like a recording change (see finding 5), but I found no official explanation. The model was trained on those years.
5. **Associations only.** The model cannot show what causes a crash to be serious.

## What I'd do next

1. Ask the Department of Transport and Planning whether crash recording changed between 2017 and mid-2019.
2. Add traffic volumes to compare crash risk between areas, not just severity.
