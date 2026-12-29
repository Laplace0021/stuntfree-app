import unittest
from types import SimpleNamespace

from app.services.dashboard_service import (
    build_growth_chart,
    format_measurement_date,
    format_measurement_value,
)


class DashboardServiceTests(unittest.TestCase):
    def test_formats_iso_timestamp_as_date_only(self):
        self.assertEqual(
            format_measurement_date("2026-12-15T10:42:18.123Z"),
            "2026-12-15",
        )

    def test_formats_birth_date_with_timestamp_as_date_only(self):
        self.assertEqual(
            format_measurement_date("2020-04-03T00:00:00.000Z"),
            "2020-04-03",
        )

    def test_formats_measurements_with_at_most_two_decimals(self):
        self.assertEqual(format_measurement_value(12.3), "12.3")
        self.assertEqual(format_measurement_value(12.345), "12.35")

    def test_builds_height_and_weight_lines_in_date_order(self):
        logs = [
            SimpleNamespace(data={
                "tanggal_ukur": "2026-02-01T10:00:00",
                "tinggi_badan": 75.0,
                "berat_badan": 8.25,
            }),
            SimpleNamespace(data={
                "tanggal_ukur": "2026-01-01T10:00:00",
                "tinggi_badan": 73.5,
                "berat_badan": 8.0,
            }),
        ]

        chart = build_growth_chart(logs)

        self.assertEqual(chart["height"]["values"], [73.5, 75.0])
        self.assertEqual(chart["weight"]["values"], [8.0, 8.25])
        self.assertEqual(chart["labels"], ["2026-01-01", "2026-02-01"])
        self.assertEqual(len(chart["height"]["points"]), 2)
        self.assertEqual(len(chart["weight"]["points"]), 2)

    def test_chart_centers_one_measurement_and_keeps_gaps_aligned(self):
        logs = [{"tanggal_ukur": "2026-01-01", "tinggi_badan": 72}]
        self.assertEqual(build_growth_chart(logs)["height"]["points"][0]["x"], 50)
        logs.extend([
            {"tanggal_ukur": "2026-02-01", "berat_badan": 9},
            {"tanggal_ukur": "2026-03-01", "tinggi_badan": 74},
        ])
        chart = build_growth_chart(logs)
        self.assertEqual([p["x"] for p in chart["height"]["points"]], [0, 100])
        self.assertEqual(chart["weight"]["points"][0]["x"], 50)

    def test_empty_history_has_no_lines(self):
        chart = build_growth_chart([])

        self.assertEqual(chart["height"]["points"], [])
        self.assertEqual(chart["weight"]["points"], [])


if __name__ == "__main__":
    unittest.main()
