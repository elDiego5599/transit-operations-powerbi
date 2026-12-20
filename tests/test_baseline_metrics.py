"""Tests for baseline_metrics reference calculations."""
import unittest

import baseline_metrics as bm


class TestBaselineMetrics(unittest.TestCase):
    def setUp(self):
        self.route_hour_rows = [
            {
                "service_date": "2026-11-25",
                "route_id": "1",
                "direction_id": "0",
                "local_hour": "8",
                "station_id": "93",
                "scheduled_headway_p50_s": "600",
                "is_frequent": "True",
                "valid_adherence_count": "60",
                "on_time_count": "30",
            },
            {
                "service_date": "2026-11-25",
                "route_id": "1",
                "direction_id": "1",
                "local_hour": "8",
                "station_id": "94",
                "scheduled_headway_p50_s": "600",
                "is_frequent": "True",
                "valid_adherence_count": "50",
                "on_time_count": "25",
            },
            {
                "service_date": "2026-11-25",
                "route_id": "Red",
                "direction_id": "0",
                "local_hour": "8",
                "station_id": "70061",
                "scheduled_headway_p50_s": "300",
                "is_frequent": "True",
                "valid_adherence_count": "100",
                "on_time_count": "90",
            },
        ]
        # Scheduled 600s -> bunching < 150s, gapping > 900s
        self.headway_rows = [
            {
                "service_date": "2026-11-25",
                "route_id": "1",
                "direction_id": "0",
                "station_id": "93",
                "stop_id": "93",
                "local_hour": "8",
                "headway_s": "120",  # bunching
            },
            {
                "service_date": "2026-11-25",
                "route_id": "1",
                "direction_id": "0",
                "station_id": "93",
                "stop_id": "93",
                "local_hour": "8",
                "headway_s": "600",  # normal
            },
            {
                "service_date": "2026-11-25",
                "route_id": "1",
                "direction_id": "0",
                "station_id": "93",
                "stop_id": "93",
                "local_hour": "8",
                "headway_s": "950",  # gapping
            },
            {
                "service_date": "2026-11-25",
                "route_id": "1",
                "direction_id": "0",
                "station_id": "999",  # unmatched station -> excluded from bunching/gapping denominator
                "stop_id": "999",
                "local_hour": "8",
                "headway_s": "50",
            },
        ]

    def test_percentile_inc_matches_dax_linear_interpolation(self):
        self.assertAlmostEqual(bm.percentile_inc([100, 200, 300, 400], 0.5), 250.0)
        self.assertAlmostEqual(bm.percentile_inc([100, 200, 300, 400], 0.9), 370.0)
        self.assertIsNone(bm.percentile_inc([], 0.5))

    def test_system_metrics_on_time_headways_and_bunching_gapping(self):
        sys_m = bm.compute_system_metrics(self.route_hour_rows, self.headway_rows)
        self.assertEqual(sys_m["valid_adherence_count"], 210)
        self.assertEqual(sys_m["on_time_count"], 145)
        self.assertAlmostEqual(sys_m["on_time_pct"], 145 / 210)
        self.assertEqual(sys_m["headway_count"], 4)
        self.assertAlmostEqual(sys_m["headway_p50_s"], 360.0)
        self.assertEqual(sys_m["headway_baseline_count"], 3)
        self.assertEqual(sys_m["bunching_count"], 1)
        self.assertEqual(sys_m["gapping_count"], 1)
        self.assertAlmostEqual(sys_m["bunching_pct"], 1 / 3)
        self.assertAlmostEqual(sys_m["gapping_pct"], 1 / 3)

    def test_critical_route_flag_requires_100_obs_and_10pp_shortfall(self):
        sys_m = bm.compute_system_metrics(self.route_hour_rows, self.headway_rows)
        routes = bm.compute_route_metrics(
            self.route_hour_rows,
            self.headway_rows,
            sys_m["on_time_pct"],
        )
        by_id = {r["route_id"]: r for r in routes}
        # System on-time = 145/210 = 69.05%; Route 1 = 55/110 = 50.00% -> 19.05pp shortfall, 110 obs -> critical
        self.assertTrue(by_id["1"]["is_critical"])
        # Red = 90/100 = 90.00% -> not critical
        self.assertFalse(by_id["Red"]["is_critical"])


if __name__ == "__main__":
    unittest.main()
