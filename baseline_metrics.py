"""Reference calculations from exported CSVs to validate Power BI DAX measures."""
import csv
import math
from collections import defaultdict
from pathlib import Path


BUNCHING_RATIO = 0.25
GAPPING_RATIO = 1.5
CRITICAL_MIN_OBS = 100
CRITICAL_SHORTFALL_PP = 0.10


def percentile_inc(values, q):
    """Return inclusive percentile matching Excel/DAX PERCENTILEX.INC."""
    if not values:
        return None
    s = sorted(values)
    if len(s) == 1:
        return float(s[0])
    idx = q * (len(s) - 1)
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return float(s[lo])
    frac = idx - lo
    return float(s[lo] + frac * (s[hi] - s[lo]))


def _parse_float(raw):
    if raw is None or raw == "":
        return None
    return float(raw)


def _sched_lookup(route_hour_rows):
    lookup = {}
    for r in route_hour_rows:
        sched = _parse_float(r.get("scheduled_headway_p50_s"))
        if sched is not None and sched > 0:
            key = (
                r["service_date"],
                r["route_id"],
                str(r["direction_id"]),
                str(r["local_hour"]),
                str(r["station_id"]),
            )
            lookup[key] = sched
    return lookup


def _aggregate_group(rh_rows, hw_rows, sched_map):
    valid_obs = sum(int(r["valid_adherence_count"]) for r in rh_rows)
    on_time = sum(int(r["on_time_count"]) for r in rh_rows)
    on_time_pct = (on_time / valid_obs) if valid_obs else 0.0

    hw_vals = [float(r["headway_s"]) for r in hw_rows]
    baseline_count = 0
    bunching_count = 0
    gapping_count = 0
    for r in hw_rows:
        key = (
            r["service_date"],
            r["route_id"],
            str(r["direction_id"]),
            str(r["local_hour"]),
            str(r["station_id"]),
        )
        sched = sched_map.get(key)
        if sched is None:
            continue
        baseline_count += 1
        hw = float(r["headway_s"])
        if hw < BUNCHING_RATIO * sched:
            bunching_count += 1
        elif hw > GAPPING_RATIO * sched:
            gapping_count += 1

    return {
        "valid_adherence_count": valid_obs,
        "on_time_count": on_time,
        "on_time_pct": on_time_pct,
        "headway_count": len(hw_vals),
        "headway_p50_s": percentile_inc(hw_vals, 0.50),
        "headway_p90_s": percentile_inc(hw_vals, 0.90),
        "headway_baseline_count": baseline_count,
        "bunching_count": bunching_count,
        "gapping_count": gapping_count,
        "bunching_pct": (bunching_count / baseline_count) if baseline_count else None,
        "gapping_pct": (gapping_count / baseline_count) if baseline_count else None,
    }


def compute_system_metrics(route_hour_rows, headway_rows):
    """Compute system-wide KPIs across all provided rows."""
    sched_map = _sched_lookup(route_hour_rows)
    return _aggregate_group(route_hour_rows, headway_rows, sched_map)


def compute_route_metrics(
    route_hour_rows,
    headway_rows,
    system_on_time_pct,
    min_obs=CRITICAL_MIN_OBS,
    shortfall_pp=CRITICAL_SHORTFALL_PP,
):
    """Compute per-route KPIs and critical route flags."""
    sched_map = _sched_lookup(route_hour_rows)
    rh_by_route = defaultdict(list)
    hw_by_route = defaultdict(list)
    for r in route_hour_rows:
        rh_by_route[r["route_id"]].append(r)
    for r in headway_rows:
        hw_by_route[r["route_id"]].append(r)

    results = []
    for route_id in sorted(set(rh_by_route) | set(hw_by_route)):
        m = _aggregate_group(rh_by_route[route_id], hw_by_route[route_id], sched_map)
        shortfall = system_on_time_pct - m["on_time_pct"]
        m["route_id"] = route_id
        m["shortfall_pp"] = shortfall
        m["is_critical"] = (
            m["valid_adherence_count"] >= min_obs and shortfall >= shortfall_pp
        )
        results.append(m)
    return results


def _load_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main(data_dir=None):
    base = Path(data_dir) if data_dir else Path(__file__).parent / "data"
    rh = _load_csv(base / "fact_route_hour.csv")
    hw = _load_csv(base / "fact_headway.csv")
    dim_route = {r["route_id"]: r for r in _load_csv(base / "dim_route.csv")}
    dim_date = {r["service_date"]: r["day_type"] for r in _load_csv(base / "dim_date.csv")}

    sys_m = compute_system_metrics(rh, hw)
    routes = compute_route_metrics(rh, hw, sys_m["on_time_pct"])
    critical = sorted(
        [r for r in routes if r["is_critical"]],
        key=lambda x: x["shortfall_pp"],
        reverse=True,
    )

    print("=== SYSTEM KPIS ===")
    print(f"Valid adherence obs : {sys_m['valid_adherence_count']:,}")
    print(f"On-time obs         : {sys_m['on_time_count']:,}")
    print(f"On-time %           : {sys_m['on_time_pct'] * 100:.2f}%")
    print(f"Headway events      : {sys_m['headway_count']:,}")
    print(f"Headway p50         : {sys_m['headway_p50_s']:.1f} s ({sys_m['headway_p50_s'] / 60:.2f} min)")
    print(f"Headway p90         : {sys_m['headway_p90_s']:.1f} s ({sys_m['headway_p90_s'] / 60:.2f} min)")
    print(f"Headway w/ baseline : {sys_m['headway_baseline_count']:,}")
    print(f"Bunching %          : {sys_m['bunching_pct'] * 100:.2f}% ({sys_m['bunching_count']:,})")
    print(f"Gapping %           : {sys_m['gapping_pct'] * 100:.2f}% ({sys_m['gapping_count']:,})")
    print(f"Critical routes     : {len(critical)}")

    print("\n=== TOP 10 CRITICAL ROUTES (BY SHORTFALL) ===")
    for r in critical[:10]:
        meta = dim_route.get(r["route_id"], {})
        name = meta.get("route_short_name") or r["route_id"]
        mode = meta.get("mode", "?")
        b_str = f"{r['bunching_pct'] * 100:.1f}%" if r["bunching_pct"] is not None else "n/a"
        g_str = f"{r['gapping_pct'] * 100:.1f}%" if r["gapping_pct"] is not None else "n/a"
        p50_str = f"{r['headway_p50_s'] / 60:.1f}m" if r["headway_p50_s"] is not None else "n/a"
        print(
            f"Route {name:>6} ({mode:<6}) | on-time {r['on_time_pct']*100:5.1f}% "
            f"(shortfall {r['shortfall_pp']*100:4.1f}pp, n={r['valid_adherence_count']:>5}) | "
            f"hw_n={r['headway_count']:>4} p50={p50_str:>5} bunch={b_str:>5} gap={g_str:>5}"
        )

    print("\n=== ON-TIME % BY DAY TYPE ===")
    by_day = defaultdict(list)
    for r in rh:
        by_day[dim_date[r["service_date"]]].append(r)
    for dt in ["Weekday", "Saturday", "Sunday"]:
        rows = by_day[dt]
        obs = sum(int(x["valid_adherence_count"]) for x in rows)
        ot = sum(int(x["on_time_count"]) for x in rows)
        print(f"{dt:<10}: {ot / obs * 100:.2f}% (n={obs:,})")

    print("\n=== WORST HOURS (WEEKDAY, >= 1000 OBS) ===")
    by_hr = defaultdict(list)
    for r in by_day["Weekday"]:
        by_hr[int(r["local_hour"])].append(r)
    hr_stats = []
    for hr, rows in by_hr.items():
        obs = sum(int(x["valid_adherence_count"]) for x in rows)
        ot = sum(int(x["on_time_count"]) for x in rows)
        if obs >= 1000:
            hr_stats.append((ot / obs, hr, obs))
    for pct, hr, obs in sorted(hr_stats)[:8]:
        print(f"Hour {hr:02d}:00 | {pct * 100:5.2f}% (n={obs:,})")


if __name__ == "__main__":
    main()
