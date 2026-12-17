# Plan

## Goal
Show a manager how I present operational data for fast decisions: a two-page Power BI report on MBTA reliability with a star schema, basic DAX, hour and day filters, and three written recommendations.

## Decisions
| Topic | Decision | Why |
|---|---|---|
| Data source | MBTA marts from my pipeline | Public data, already clean and validated |
| Data in repo | Yes, about 11 MB of CSV plus export script | Reproducible and previewable on GitHub; attribution in README |
| Window | 2026-11-25 to 2026-12-15, minus Thanksgiving Day | All data available; holiday service skews the baseline |
| Facts | `fact_route_hour`, `fact_headway` | Rates come from route-hour; percentiles need events |
| Dims | `dim_route`, `dim_date`, `dim_hour` | Enough for hour and day filters, nothing more |
| Critical route | 100+ valid observations and on-time 10+ points below system | Bunching is sparse, on-time covers 159 routes |
| Authoring | Power BI Desktop on Windows (PBIP) | Desktop has no macOS build; commit `.pbip` (TMDL + PBIR) and PNGs |

## Steps
1. [x] Add `export_marts.py` (DuckDB read-only to CSV) and generate `data/`.
2. [x] Build model and measures in Power BI; validate totals against `baseline_metrics.py`.
3. [x] Build page 1 (System pulse) and page 2 (Diagnose).
4. [x] Write three recommendations from the data, each tied to a route and time window.
5. [x] Capture clean screenshots and update the README.

## Out of scope
Segment speeds, maps, refresh automation, row-level security, service publishing, custom themes, CI.

## Risks
- No macOS authoring: needs a Windows machine or VM.
- Short window: label the snapshot dates on the report.
- Headway coverage limited to frequent routes: show sample size next to the metric.
