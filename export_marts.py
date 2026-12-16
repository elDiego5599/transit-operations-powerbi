"""Export the MBTA marts used by the Power BI report to CSV (read-only)."""
import csv
import sys
from pathlib import Path

import duckdb

START, END, HOLIDAY = "2026-11-25", "2026-12-15", "2026-11-26"
WINDOW = f"service_date between '{START}' and '{END}' and service_date <> '{HOLIDAY}'"

QUERIES = {
    "route_hour": f"""
        select service_date, route_id, direction_id, local_hour, station_id,
               scheduled_headway_p50_s, is_frequent, valid_adherence_count,
               cast(round(on_time_share * valid_adherence_count) as bigint) as on_time_count
        from marts.agg_route_hour_reliability
        where {WINDOW} and valid_adherence_count > 0
        order by 1, 2, 3, 4, 5""",
    "headway": f"""
        select service_date, route_id, direction_id, station_id, stop_id,
               hour(crossing_local) as local_hour, headway_s
        from marts.fct_headways
        where {WINDOW} and headway_status = 'valid'
        order by 1, 2, 3, 4, 5, 6""",
    "dim_route": """
        select route_id, route_short_name, route_long_name, mode, route_type, route_color
        from marts.dim_routes where is_in_scope order by route_id""",
    "dim_date": f"""
        select d::date as service_date,
               case dayofweek(d) when 0 then 'Sunday' when 6 then 'Saturday'
                    else 'Weekday' end as day_type
        from generate_series(date '{START}', date '{END}', interval 1 day) t(d)
        where d::date <> date '{HOLIDAY}' order by 1""",
    "dim_hour": """
        select h as hour,
               case when h between 6 and 9 then 'AM peak'
                    when h between 16 and 19 then 'PM peak'
                    else 'Off peak' end as period
        from range(0, 24) t(h) order by 1""",
}
FILES = {"dim_route": "dim_route.csv", "dim_date": "dim_date.csv", "dim_hour": "dim_hour.csv",
         "route_hour": "fact_route_hour.csv", "headway": "fact_headway.csv"}


def query(con, name):
    cur = con.execute(QUERIES[name])
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def export(con, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, fname in FILES.items():
        rows = query(con, name)
        cols = [c[0] for c in con.execute(QUERIES[name]).description]
        with open(out / fname, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    db = sys.argv[1]
    export(duckdb.connect(db, read_only=True), Path(__file__).parent / "data")
