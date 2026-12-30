# Findings

The percentages below are the share of injury crashes that were fatal or serious, which I call "serious" for short. They cover 2012–2025 unless I say otherwise, and they show what tends to go together rather than what causes what.

## Data

- I downloaded the data on 1 November 2026, and the exact files are recorded in `data/raw/MANIFEST.json`.
- We have 202,293 injury crashes from 2012 to 2026. Only 228 of these are from 2026, so whenever we compare years we stop at 2025.
- I dropped 4 crashes where nobody was injured, and there were no duplicate crashes.
- 200,093 crashes had more than one location row, so I kept one row for each. If the rows disagreed on the type of area (3,148 crashes), I kept the more urban one. Another 1,294 crashes have no location at all.
- Overall, 37.5% of the crashes were fatal or serious.

## Exploratory findings

1. **Higher speed zones have more serious crashes.** If we look at 100 km/h zones, half of the injury crashes were fatal or serious (50.2%), whereas in 50 km/h zones it was about a third (34.8%). So I think it makes sense to lower speed limits where possible, and to keep enforcing the limits we already have.
2. **Road type matters as well as speed.** If we keep the speed limit at 100 km/h and only change the type of road, 40.3% of freeway crashes were serious, compared with 53.5% on other roads. Since the limit is the same, this suggests that better road infrastructure may help keep drivers safer.
3. **Motorcycle crashes are much more often serious.** When a motorcycle was involved, 49.0% of crashes were serious, compared with 35.6% of the rest, and it was also the feature our model relied on the most. So I think there is a good case for a campaign on just how dangerous motorcycle crashes can be.
4. **Late-night crashes are more often serious.** Between midnight and 6am, 48.9% of crashes were serious, compared with 35–40% at other times. This could have just been people driving faster on emptier roads, but the gap is still there when we look at low, medium and high speed zones separately. More public transport late at night could give people an alternative to driving, although our data can't tell us whether alcohol, fatigue or something else is behind it.
5. **The 2017–18 jump in severity is probably not more danger.** The serious share rose from 38.5% in 2016 to 45.1% in 2018, which looks alarming at first. However, the number of serious crashes actually fell slightly (6,072 to 5,760), and it was the minor crashes that fell the most (9,707 to 7,005). If we then split these by whether police attended the scene, minor crashes fell by 43% where they didn't attend and only 19% where they did. To me this indicates a change in how crashes were recorded, maybe a policy change, rather than the roads becoming more dangerous.

## Model

- **Best model:** gradient boosting did the best on the validation years (2021–22), so that is the one we use.
- **ROC-AUC on the test years: 0.684.** This stands for the area under the receiver operating characteristic curve. If we pick a random serious crash and a random minor one, it is the chance that the model ranks the serious one higher, so 0.5 would be guessing.
- **PR-AUC on the test years: 0.527.** This stands for the area under the precision-recall curve, and it tells us how well the model finds serious crashes without too many false alarms. Guessing would give 0.346.
- **What the model relies on the most:** if we shuffle one column at a time and see how much the score drops, the biggest drops are for whether a motorcycle was involved (0.051), the number of vehicles in the crash (0.038), the speed zone (0.038) and whether an older driver was involved (0.020).
- **Adding the type of crash:** this only helps a little, taking the scores to 0.700 ROC-AUC and 0.546 PR-AUC. Since we only know the type of crash after it has happened, I kept the model without it as the main one.
- **My improvement:** I added road class to see if it would help. It made no real difference to the score (PR-AUC of 0.527, against 0.527–0.529 in runs without it), but it did lead to finding 2. It also helps explain why severity dips at 110 km/h, since 86% of those crashes are on freeways.
- **Where the model is weaker:** it does worse in the Melbourne CBD (ROC-AUC of 0.603, although there are only 488 crashes) and late at night (0.657), compared with 0.684 overall.

## Limitations

1. **No exposure data.** We don't know how much traffic each road has or how far people drive, so we can say how serious a crash is likely to be, but not how likely a crash is to happen.
2. **Missing causes.** Alcohol, fatigue and the actual speed of the vehicles aren't in the data I used, so we can't tell which of them is behind a pattern such as the late-night one.
3. **Uneven recording.** Seatbelt or helmet use is unknown for about 131,000 people, and the light condition is unknown more often in minor crashes (3.7%) than in serious ones (1.2%), so less serious crashes may simply have less detail written down.
4. **Possible change over time.** The drop in minor crashes in 2017–18 looks like a recording change (see finding 5), but I couldn't find an official explanation. Since the model was trained on those years, it may have picked up some of this.
5. **Associations only.** We can see what tends to go with serious crashes, but this doesn't tell us what causes them.

## What I'd do next

1. I would ask the Department of Transport and Planning whether the way crashes are recorded changed between 2017 and mid-2019, since that would settle the question in finding 5.
2. I would add traffic volumes, so that we could compare how likely crashes are in different areas and not only how serious they are.
