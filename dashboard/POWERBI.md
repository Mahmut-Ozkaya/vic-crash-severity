# Building the Power BI or Tableau version

Analyst job ads often ask for Power BI or Tableau specifically, so a BI-tool version of the dashboard is worth the extra evening.

## 1. Export the data

```bash
crashrisk export
```

This writes CSVs to `data/processed/exports/`:

- `crashes.csv`: one row per injury crash. Build the dashboard from this.
- `01_severity_by_year.csv` … `08_data_quality.csv`: the saved SQL analyses, pre-aggregated.

## 2a. Power BI Desktop (free, Windows only)

1. **Get data → Text/CSV →** `crashes.csv`. Check that `serious` is a whole number and `accident_date` is a date.
2. Create measures (Modeling → New measure):
   ```DAX
   Injury Crashes = COUNTROWS ( crashes )
   Fatal or Serious = SUM ( crashes[serious] )
   Serious Rate = DIVIDE ( [Fatal or Serious], [Injury Crashes] )
   ```
   Format `Serious Rate` as a percentage.
3. Suggested page layout:
   - Cards: Injury Crashes, Fatal or Serious, Serious Rate
   - Line/column chart: `year` × Injury Crashes, with Serious Rate on a secondary axis
   - Matrix heatmap: rows = weekday, columns = `hour`, values = Serious Rate, with conditional formatting
   - Bar charts: Serious Rate by `speed_zone_label` and by `light_condition_desc`
   - Map: `latitude` / `longitude`, filtered to `serious = 1`
   - Slicers: `year`, `deg_urban_name`, `speed_zone_label`
4. Publishing to the web needs a work or school account. Otherwise, add screenshots to the README and commit the `.pbix` file.

## 2b. Tableau Public (free, Windows and Mac, shareable link)

1. Connect → Text file → `crashes.csv`.
2. Calculated field `Serious Rate`: `SUM([Serious]) / COUNT([Accident No])`.
3. Build the same views as above, combine them in a dashboard, then **File → Save to Tableau Public**. You get a public URL to put on your CV and in the README.

Whichever tool you use, put the data attribution on the dashboard:
*Source: Victoria Road Crash Data, Department of Transport and Planning, CC BY 4.0.*
