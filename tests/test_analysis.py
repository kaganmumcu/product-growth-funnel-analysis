from pathlib import Path
import unittest

from src.analyze import build_results


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class AnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = build_results(
            PROJECT_ROOT / "data" / "demo_product_growth.csv",
            PROJECT_ROOT / "sql" / "analysis.sql",
        )

    def test_source_grid_is_complete_and_valid(self):
        quality = self.results["data_quality"]
        self.assertTrue(quality["passed"])
        self.assertEqual(quality["row_count"], 32)
        self.assertEqual(quality["week_count"], 8)
        self.assertEqual(quality["channel_count"], 4)

    def test_overall_totals_reconcile(self):
        overall = self.results["overall"]
        self.assertEqual(overall["signups"], 10_189)
        self.assertEqual(overall["paid_conversions"], 2_059)
        self.assertEqual(overall["revenue_usd"], 426_880)
        self.assertAlmostEqual(
            overall["paid_conversion_rate"], 2_059 / 10_189, places=12
        )

    def test_paid_search_endpoint_declines(self):
        paid = next(
            row
            for row in self.results["channel_change"]
            if row["acquisition_channel"] == "Paid Search"
        )
        self.assertEqual(paid["first_signups"], 360)
        self.assertEqual(paid["last_signups"], 530)
        self.assertAlmostEqual(paid["first_paid_conversion_rate"], 60 / 360)
        self.assertAlmostEqual(paid["last_paid_conversion_rate"], 49 / 530)
        self.assertAlmostEqual(paid["paid_conversion_change_pp"], -7.4213836478)

    def test_recovery_scenario_is_mechanical_and_reconciles(self):
        scenario = self.results["paid_search_recovery_scenario"]
        expected_paid = 530 * (60 / 360)
        self.assertAlmostEqual(scenario["modeled_paid_conversions"], expected_paid)
        self.assertAlmostEqual(
            scenario["modeled_incremental_weekly_revenue_usd"],
            (expected_paid - 49) * 200,
        )


if __name__ == "__main__":
    unittest.main()
