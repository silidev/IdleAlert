"""Tests for idle_alert.metrics."""

from __future__ import annotations

import unittest

from idle_alert.metrics import compute_cpu_percent


class MetricsTests(unittest.TestCase):
    def test_compute_cpu_percent_normal_load(self) -> None:
        # kernel delta = 100 (includes 75 idle), user delta = 0 -> 25% busy
        pct = compute_cpu_percent((1000, 2000, 500), (1075, 2100, 500))
        self.assertAlmostEqual(pct, 25.0)

    def test_compute_cpu_percent_zero_delta(self) -> None:
        pct = compute_cpu_percent((100, 200, 300), (100, 200, 300))
        self.assertEqual(pct, 0.0)

    def test_compute_cpu_percent_clamped_to_100(self) -> None:
        pct = compute_cpu_percent((100, 200, 300), (100, 300, 400))
        self.assertEqual(pct, 100.0)


if __name__ == "__main__":
    unittest.main()
