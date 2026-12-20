# Transit operations dashboard (Power BI)

This is a two-page Power BI report on MBTA reliability data. I built it to show how I model transit data and lay out a view a manager can read quickly and act on.

Complete. The semantic model, DAX definitions, two-page PBIP report, and screenshots are all in this repository.

## What it answers

- Are buses and trains running on time, and where are the gaps worst?
- How long do riders wait between vehicles (headway p50 and p90)?
- Which routes need attention first, and at what hours?

## Summary (2026-11-25 to 2026-12-15, excluding Thanksgiving)

- System on-time: 56.7% (224,100 of 395,486 valid observations).
- Headway p50 / p90: 15.8 min / 48.9 min across 45,903 valid headway events.
- Bunching / gapping: 4.6% bunching (`headway_s < 0.25 * scheduled_p50`) and 14.0% gapping (`headway_s > 1.5 * scheduled_p50`) across 45,614 events with a scheduled baseline.
- Critical routes: 11 routes with at least 100 observations and on-time performance at least 10 percentage points below the system average.

### Three recommendations

1. **Add PM peak rail and Green Line E capacity (16:00-17:00).** Green Line E (37.9% on-time, 20.5% gapping, n=17,168) and the Red Line (43.8% on-time, 15.4% gapping, n=18,400) account for heavy delays during weekday 16:00-17:00, when the system drops to 51.9%-53.8% on-time. Run peak short-turn trains and prioritize signal clearance.
2. **Hold by headway on bus routes 28 and 16.** Routes 28 (44.3% on-time, n=7,405) and 16 (46.2% on-time, n=4,520) bunch often (14.4%-14.5%) and leave wide gaps (19.4%). Move dispatch from schedule adherence to headway-based holding at key terminals.
3. **Check the schedule on route 37 and the 08:00 AM peak.** Route 37 trails the system by 21.2 pp (35.5% on-time, 24.8% gapping, n=1,031), and weekday 08:00 is the lowest single hour (51.2%, n=4,560). Recalibrate running times on route 37 before adding buses.

## Report

| Page | What is on it | Screenshot |
|---|---|---|
| System pulse | KPI strip (on-time %, headway p50, headway p90, sample size, critical routes), on-time by hour, critical routes ranked worst to best, three recommendations, day type and period slicers | [system_pulse.png](dashboard/screenshots/system_pulse.png) |
| Diagnose | Route table (on-time, bunching, gapping, p50, p90, sample size, critical flag), scheduled vs actual headway, hour-by-day heatmap, route drill-through | [diagnose.png](dashboard/screenshots/diagnose.png) |

![System pulse](dashboard/screenshots/system_pulse.png)

![Diagnose](dashboard/screenshots/diagnose.png)

## Data

The numbers come from public MBTA GTFS Realtime and GTFS feeds, processed through my [MBTA reliability pipeline](https://github.com/elDiego5599/mbta-reliability-pipeline) (dbt marts on DuckDB). The snapshot runs from 2026-11-25 to 2026-12-15, excluding Thanksgiving Day, and sits in `data/` as small CSVs. Data credit: MBTA open data.

## Model

The model uses a star schema with two fact tables at different grains:

- `fact_route_hour`: one row per date, route, direction, and local hour (adherence and rate metrics).
- `fact_headway`: one row per valid observed headway (for exact p50 and p90 wait times).
- Dimensions: `dim_route`, `dim_date`, `dim_hour`.

## Key definitions

- On-time: arrival between 60 s early and 300 s late against the schedule.
- On-time %: `DIVIDE(SUM(on_time_count), SUM(valid_adherence_count))`.
- Headway p50 and p90: `MEDIANX` and `PERCENTILEX.INC` over event-level headways, not hourly aggregates.
- Critical route: at least 100 valid adherence observations and on-time % at least 10 percentage points below the system average, ranked by shortfall.

## Reproduce

1. Run `export_marts.py` against the pipeline warehouse (read-only) to regenerate `data/`.
2. Run `python baseline_metrics.py` (and `python -m unittest discover -s tests -p "test_baseline_metrics.py"`) to check the reference totals from `data/`.
3. Open `dashboard/transit_operations.pbip` in Power BI Desktop (Windows).
4. If you cloned the repo somewhere else, update the `DataDir` Power Query parameter to your local `data/` folder before refreshing. You can edit it in Power BI Desktop (Home -> Transform data -> Edit parameters) or directly in `dashboard/transit_operations.SemanticModel/definition/expressions.tmdl` (currently `c:\Users\Diego\Documents\transit-operations-powerbi\data`). See [docs/model.md](docs/model.md) for the schema and DAX measures.

## Limits

- This is a fixed three-week snapshot, not a live report.
- Headway events cover 157 routes with uneven sample sizes, so the report shows the sample size next to each headway number. On-time metrics cover 159 routes.
- Bunching rarely happens on rail, so it helps diagnose issues rather than rank routes.
- In the screenshots, the slicer placeholder (`Todas`) and decimal comma (`,`) come from the Power BI Desktop locale on the machine where I captured them. The semantic model itself uses `en-US`.
