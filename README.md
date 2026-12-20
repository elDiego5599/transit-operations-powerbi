# Transit Operations Dashboard (Power BI)

A two-page executive dashboard that turns MBTA reliability data into three operational decisions. I built it to show how I model transit data and present it so a manager can act in under a minute.

> Status: complete. The semantic model, DAX specification, two-page PBIP report and screenshots are committed in this repository.

## What it answers

- Are buses and trains on time, and where is the gap worst?
- How long do riders wait between vehicles (headway p50 and p90)?
- Which routes are critical, and at which hours do they need reinforcement?

## Executive Summary (2026-11-25 to 2026-12-15, excl. Thanksgiving)

- **System On-Time %**: 56.7% (224,100 of 395,486 valid observations).
- **Headway p50 / p90**: 15.8 min / 48.9 min across 45,903 valid headway events.
- **Bunching / Gapping**: 4.6% bunching (`headway_s < 0.25 * scheduled_p50`) and 14.0% gapping (`headway_s > 1.5 * scheduled_p50`) across 45,614 events with a scheduled baseline.
- **Critical Routes**: 11 routes with at least 100 observations and on-time performance at least 10 percentage points below the system average.

### Three Operational Recommendations

1. **Reinforce PM Peak Rail & Green Line E (16:00-17:00)**: Green Line E (37.9% on-time, 20.5% gapping, n=17,168) and Red Line (43.8% on-time, 15.4% gapping, n=18,400) drive high-volume delays during weekday 16:00-17:00 (51.9%-53.8% system on-time). Add peak short-turn trains and prioritize signal clearance.
2. **Apply Interval Holding on Bus Routes 28 & 16**: Routes 28 (44.3% on-time, n=7,405) and 16 (46.2% on-time, n=4,520) show severe bunching (14.4%-14.5%) paired with gapping (19.4%). Switch dispatch from schedule adherence to headway-based holding at key terminals.
3. **Audit Schedule Baseline on Route 37 & AM Peak 08:00**: Route 37 has the worst system shortfall (-21.2 pp, 35.5% on-time, 24.8% gapping, n=1,031), while weekday 08:00 is the lowest single hour (51.2%, n=4,560). Recalibrate running times on Route 37 before adding fleet.

## Report

| Page | Purpose | Screenshot |
|---|---|---|
| System pulse | KPI strip (on-time %, headway p50, headway p90, sample size, critical routes), on-time by hour, critical routes, three written recommendations, day type and period slicers | [system_pulse.png](dashboard/screenshots/system_pulse.png) |
| Diagnose | Route table (on-time, bunching, gapping, p50, p90, sample size, critical flag), scheduled vs actual headway, hour by day heatmap, route drill-through | [diagnose.png](dashboard/screenshots/diagnose.png) |

![System pulse](dashboard/screenshots/system_pulse.png)

![Diagnose](dashboard/screenshots/diagnose.png)

## Data

Source: public MBTA GTFS Realtime and GTFS data, processed by my [MBTA reliability pipeline](https://github.com/elDiego5599/mbta-reliability-pipeline) (dbt marts on DuckDB). The extract covers 2026-11-25 to 2026-12-15 (Thanksgiving Day excluded) and is committed as small CSVs in `data/`. Data attribution: MBTA open data.

## Model

Star schema, two facts at different grains:

- `fact_route_hour`: one row per date, route, direction and local hour (adherence and rate metrics).
- `fact_headway`: one row per valid observed headway (used for true p50 and p90).
- Dimensions: `dim_route`, `dim_date`, `dim_hour`.

## Key definitions

- On-time: arrival between 60 s early and 300 s late versus schedule.
- On-time %: `DIVIDE(SUM(on_time_count), SUM(valid_adherence_count))`.
- Headway p50 and p90: `MEDIANX` and `PERCENTILEX.INC` over event-level headways, never over hourly aggregates.
- Critical route: at least 100 valid adherence observations and on-time % at least 10 points below the system average, ranked by shortfall.

## Reproduce

1. Run `export_marts.py` against the pipeline warehouse (read-only) to regenerate `data/`.
2. Run `python baseline_metrics.py` (and `python -m unittest discover -s tests -p "test_baseline_metrics.py"`) to verify reference totals from `data/`.
3. Open `dashboard/transit_operations.pbip` in Power BI Desktop (Windows).
4. If your clone is in a different folder, update the `DataDir` Power Query parameter (Home -> Transform data -> Edit parameters, or `dashboard/transit_operations.SemanticModel/definition/expressions.tmdl`, currently set to `c:\Users\Diego\Documents\transit-operations-powerbi\data`) to point to your local `data/` directory, then refresh. See [docs/model.md](docs/model.md) for the star schema and DAX definitions.

## Limits

- Fixed three-week snapshot, not a live report.
- Headway events cover 157 routes with uneven sample sizes, so the report shows the sample size next to each headway metric; on-time covers 159.
- Bunching is near zero on rail, so it supports diagnosis but not route ranking.
- Slicer placeholder text (`Todas`) and decimal separators (`,`) follow the Power BI Desktop display locale of the machine capturing the screenshots; the semantic model itself uses `en-US`.
