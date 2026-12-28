import unittest

import numpy as np
from src.grid import (
    CABLE,
    KV,
    SETTINGS,
    ZTR,
    F,
    fault_current,
    identify,
    idmt,
    power_flow,
    simulate,
    sweep,
)


class Protection(unittest.TestCase):
    def test_grid_balance(self):
        for scale in (0.5, 1, 1.2):
            pre, m = power_flow(scale)
            self.assertAlmostEqual(m["source_MW"] - pre.MW.sum(), m["loss_kW"] / 1000)
            self.assertLess(m["residual"], 1e-8)
            self.assertTrue((pre.A < F.pickup).all())

    def test_independent_radial_solution(self):
        # Backward/forward current sweep in physical units vs. per-unit Newton root.
        for k in [0.5, 1.0, 1.2]:
            voltage = np.full(len(F), KV / np.sqrt(3), complex)
            S = k * F.mw * (1 + 1j * np.tan(np.arccos(F.pf)))
            for _ in range(30):
                currents = np.conj(S / (3 * voltage))
                voltage = KV / np.sqrt(3) - currents.sum() * ZTR - currents * CABLE
            np.testing.assert_allclose(
                abs(voltage) * np.sqrt(3), power_flow(k)[0].kV, atol=1e-8
            )

    def test_fault_physics(self):
        def i(pos, kind):
            return fault_current("Conveyors", pos, kind, 500)

        self.assertGreater(i(5, "3-phase"), i(100, "3-phase"))
        self.assertAlmostEqual(i(50, "Line-line") / i(50, "3-phase"), np.sqrt(3) / 2)
        self.assertTrue(np.isinf(idmt(200, 200, 0.1)))
        self.assertLess(idmt(1000, 200, 0.1), idmt(500, 200, 0.1))

    def test_ambiguous(self):
        self.assertIsNone(identify(F.pickup * 2))
        self.assertIsNone(identify(F.pickup * 0.5))

    def test_failure(self):
        self.assertEqual(simulate(failed=True)["trip"], "Main incomer")
        self.assertEqual(simulate(failed=True)["retained_MW"], 0)
        self.assertAlmostEqual(simulate()["retained_MW"], 7.2)
        self.assertEqual(simulate(settings=SETTINGS["Baseline"])["healthy_out"], 3)

    def test_sweep(self):
        df = sweep()
        self.assertEqual(len(df), 480)
        self.assertEqual(
            df.groupby("plan").graded.sum().to_dict(),
            {"Baseline": 0, "Coordinated": 240},
        )
        self.assertEqual((df.healthy_out == 3).sum(), 69)
        np.testing.assert_allclose(df.interrupted_MW + df.retained_MW, 13.2)

    def test_isolated(self):
        post, stats = power_flow(1, ["Conveyors"])
        self.assertAlmostEqual(stats["demand_MW"], 10.8)
        self.assertAlmostEqual(post.at["Conveyors", "A"], 0)

    def test_breaker_travel_and_backup(self):
        r = simulate(settings=SETTINGS["Baseline"])
        self.assertTrue(0 < r["margin_ms"] < 60)
        self.assertEqual(r["trip"], "Main incomer")
        self.assertAlmostEqual(r["clear_ms"], r["primary_ms"] + 60)
        r = simulate(failed=True)
        self.assertAlmostEqual(r["clear_ms"], r["backup_ms"] + 60)
        with self.assertRaises(ValueError):
            simulate(minutes=-1)
