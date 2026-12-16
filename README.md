# Transit Operations Dashboard (Power BI)

A two-page executive dashboard that turns MBTA reliability data into three operational decisions. I built it to show how I model transit data and present it so a manager can act in under a minute.

> Status: planning. The model, report and screenshots are tracked in [docs/plan.md](docs/plan.md).

## What it answers

- Are buses and trains on time, and where is the gap worst?
- How long do riders wait between vehicles (headway p50 and p90)?
- Which routes are critical, and at which hours do they need reinforcement?

## Report

| Page | Purpose |
|---|---|
| System pulse | KPI strip (on-time %, headway p50, headway p90, critical routes), on-time by hour, worst routes, three written recommendations, day type and hour slicers |
| Diagnose | Route table (on-time, bunching, gapping, p50, p90, critical flag), scheduled vs actual headway, hour by day heatmap, route drill-through |

Screenshots will live in `dashboard/screenshots/`.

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
2. Open `dashboard/transit_operations.pbix` in Power BI Desktop (Windows) and refresh.

## Limits

- Fixed three-week snapshot, not a live report.
- Headway events cover 157 routes with uneven sample sizes, so the report shows the sample size next to each headway metric; on-time covers 159.
- Bunching is near zero on rail, so it supports diagnosis but not route ranking.
