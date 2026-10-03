"""A feladat számításait ellenőrző adatinvariánsok."""

import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "kod"))

from elemzes import (  # noqa: E402
    HUNGARY_POPULATION,
    SIM_POPULATION,
    SCALE,
    hospital_errors,
    load_official,
    load_simulation_runs,
    simulated_wave_infection_share,
    summarize_simulations,
)


class AnalysisTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.official = load_official()
        cls.runs = load_simulation_runs()
        cls.summary = summarize_simulations(cls.runs)

    def test_observed_values_preserved(self):
        data = self.official
        observed = data.loc[data.confirmed_cumulative_is_reported]
        np.testing.assert_array_equal(observed.confirmed_cumulative_reported, observed.confirmed_cumulative_estimated)
        self.assertEqual(len(data), 1030)
        self.assertEqual(int(data.confirmed_cumulative_is_reported.sum()), 723)

    def test_runs_and_derived_hospital(self):
        self.assertEqual(self.runs.groupby("series").run.nunique().to_dict(), {1: 10, 2: 10})
        row = self.runs.iloc[0]
        self.assertEqual(row.hospital_agents, row.I5_h + row.I6_h + row.R_h)
        self.assertAlmostEqual(row.hospital_scaled, row.hospital_agents * HUNGARY_POPULATION / SIM_POPULATION)
        self.assertAlmostEqual(SCALE, HUNGARY_POPULATION / SIM_POPULATION)
        self.assertEqual(self.summary.loc[self.summary.series == 1].shape[0], 945)
        self.assertEqual(self.summary.loc[self.summary.series == 2].shape[0], 595)

    def test_errors_use_identical_reported_dates(self):
        errors = hospital_errors(self.official, self.summary)
        self.assertEqual(errors.days.tolist(), [486, 486])
        self.assertTrue((errors.rmse >= errors.mae).all())
        self.assertLess(errors.loc[errors.series == 2, "mae"].iloc[0], errors.loc[errors.series == 1, "mae"].iloc[0])

    def test_wave_coverage_is_explicit(self):
        waves = simulated_wave_infection_share(self.runs)
        self.assertFalse(bool(waves.loc[(waves.wave == "5. hullám") & (waves.series == 2), "complete_wave"].iloc[0]))
        self.assertTrue(bool(waves.loc[(waves.wave == "3. hullám") & (waves.series == 1), "complete_wave"].iloc[0]))


if __name__ == "__main__":
    unittest.main()
