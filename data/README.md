# Data

Nothing in `raw/`, `processed/` or `fake/` is committed to git (it's too big, and it can be re-downloaded). `raw/MANIFEST.json` is the exception: commit it so anyone can see exactly which snapshot you analysed.

## Source

**Victoria Road Crash Data**, Department of Transport and Planning (State of Victoria)
<https://opendata.transport.vic.gov.au/dataset/victoria-road-crash-data>

- Coverage: crashes reported to Victoria Police that resulted in injury, from 1 January 2012
- Updated monthly with a lag of about 7 months, so the most recent year is incomplete
- Licence: [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/). Attribute the source wherever you publish results.
- Data dictionaries: on each resource page of the dataset (accident, person, vehicle, node, …)
- DCA codes (crash-type diagrams): *DCA Chart and Sub DCA Codes* PDF on the dataset page

## Profile of the real files (checked November 2026)

~202,000 crashes from 2012 (2026 partial: 228 crashes); ~472,000 people; ~369,000 vehicles. No duplicate accident numbers, and every row has the right number of fields. Known issues: `node.csv` lists most crashes twice, with ~3,150 conflicting urbanisation classes (handled in `sql/build/01_clean_tables.sql`); ~28% of people have restraint use "not known"; ~6.6% of crashes have an unknown speed zone (999). See PLAN.md, Phase 1, for the full table.

## Files (downloaded by `crashrisk download`)

| file | grain | used for |
|---|---|---|
| `accident.csv` (35 MB) | one row per crash | date/time, severity (target), speed zone, light, road geometry, crash type, road class (`RMA`, unused so far) |
| `person.csv` (29 MB) | one row per person | road-user type, age group, restraint use, injury level |
| `vehicle.csv` (47 MB) | one row per vehicle | vehicle type, year of manufacture |
| `node.csv` (52 MB) | ~2 rows per crash (duplicates) | LGA, urbanisation, latitude/longitude |
| `road_surface_cond.csv` (4.5 MB) | 1+ rows per crash | dry/wet/icy |
| `atmospheric_cond.csv` (5 MB) | 1+ rows per crash | clear/rain/fog/wind |
| `accident_event.csv`, `accident_location.csv`, `sub_dca.csv` | various | downloaded but not used yet; ideas for extensions |

## Synthetic data

`crashrisk demo` and the tests use invented data from `src/crashrisk/fake_data.py` with the same columns as the real files. **Never report numbers from it.**
