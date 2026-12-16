import csv
from datetime import date

import duckdb
import pytest

import export_marts as em


@pytest.fixture
def con():
    c = duckdb.connect()
    c.execute("create schema marts")
    c.execute("""create table marts.agg_route_hour_reliability (
        service_date date, route_id varchar, direction_id int, local_hour int,
        station_id varchar, scheduled_headway_p50_s double, is_frequent boolean,
        valid_adherence_count bigint, on_time_share double)""")
    c.execute("""insert into marts.agg_route_hour_reliability values
        ('2026-11-25','Red',0,8,'s1',300,true,10,0.55),
        ('2026-11-26','Red',0,8,'s1',300,true,10,0.9),
        ('2026-12-16','Red',0,8,'s1',300,true,10,0.9)""")
    c.execute("""create table marts.fct_headways (
        service_date date, route_id varchar, direction_id int, station_id varchar,
        stop_id varchar, crossing_local timestamp, headway_s double, headway_status varchar)""")
    c.execute("""insert into marts.fct_headways values
        ('2026-11-25','Red',0,'s1','p1','2026-11-25 08:10:00',280,'valid'),
        ('2026-11-25','Red',0,'s1','p1','2026-11-25 08:15:00',900,'excluded'),
        ('2026-11-26','Red',0,'s1','p1','2026-11-26 08:10:00',280,'valid')""")
    c.execute("""create table marts.dim_routes (route_id varchar, route_short_name varchar,
        route_long_name varchar, mode varchar, route_type int, route_color varchar,
        is_in_scope boolean)""")
    c.execute("insert into marts.dim_routes values ('Red','Red','Red Line','subway',1,'DA291C',true)")
    return c


def test_route_hour_filters_window_and_derives_on_time_count(con):
    rows = em.query(con, "route_hour")
    assert len(rows) == 1
    assert rows[0]["service_date"] == date(2026, 11, 25)
    assert rows[0]["on_time_count"] == 6  # round(0.55 * 10)


def test_headway_keeps_only_valid_in_window(con):
    rows = em.query(con, "headway")
    assert [r["headway_s"] for r in rows] == [280]
    assert rows[0]["local_hour"] == 8


def test_dim_date_day_type_and_excludes_thanksgiving(con):
    rows = em.query(con, "dim_date")
    dates = [r["service_date"] for r in rows]
    assert date(2026, 11, 26) not in dates
    assert len(dates) == 20
    by = {r["service_date"]: r["day_type"] for r in rows}
    assert by[date(2026, 11, 25)] == "Weekday"
    assert by[date(2026, 11, 28)] == "Saturday"
    assert by[date(2026, 11, 29)] == "Sunday"


def test_dim_hour_peaks(con):
    by = {r["hour"]: r["period"] for r in em.query(con, "dim_hour")}
    assert by[6] == "AM peak" and by[9] == "AM peak"
    assert by[16] == "PM peak" and by[19] == "PM peak"
    assert by[12] == "Off peak"


def test_write_csvs(con, tmp_path):
    em.export(con, tmp_path)
    with open(tmp_path / "dim_route.csv") as f:
        assert next(csv.DictReader(f))["route_id"] == "Red"
