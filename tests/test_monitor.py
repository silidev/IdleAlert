"""Tests for idle_alert.monitor."""

from __future__ import annotations

import unittest

from idle_alert.config import AlertConfig
from idle_alert.monitor import IdleMonitor


class MonitorTests(unittest.TestCase):
    def test_notifies_once_after_duration_and_resets_after_spike(self) -> None:
        cfg = AlertConfig(cpu_min_percent=30.0, disk_min_percent=30.0, duration_seconds=60)
        mon = IdleMonitor()

        s1 = mon.update(10.0, 5.0, 100.0, cfg)
        self.assertEqual(s1.should_notify, False)
        self.assertEqual(s1.idle_elapsed_seconds, 0.0)

        s2 = mon.update(15.0, 10.0, 159.0, cfg)
        self.assertEqual(s2.should_notify, False)
        self.assertEqual(s2.idle_elapsed_seconds, 59.0)

        s3 = mon.update(15.0, 10.0, 160.0, cfg)
        self.assertEqual(s3.should_notify, True)
        self.assertEqual(s3.notified, True)

        # Remains quiet -> no duplicate notification
        s4 = mon.update(5.0, 5.0, 220.0, cfg)
        self.assertEqual(s4.should_notify, False)
        self.assertEqual(s4.notified, True)

        # Disk IO spike resets edge trigger
        s5 = mon.update(5.0, 35.0, 225.0, cfg)
        self.assertEqual(s5.should_notify, False)
        self.assertEqual(s5.notified, False)
        self.assertEqual(s5.idle_elapsed_seconds, 0.0)

        # Quiet again for 60s -> notifies again
        mon.update(10.0, 10.0, 230.0, cfg)
        s6 = mon.update(10.0, 10.0, 290.0, cfg)
        self.assertEqual(s6.should_notify, True)

    def test_disabled_config_resets_state(self) -> None:
        mon = IdleMonitor()
        enabled_cfg = AlertConfig(enabled=True, duration_seconds=60)
        disabled_cfg = AlertConfig(enabled=False, duration_seconds=60)

        mon.update(5.0, 5.0, 10.0, enabled_cfg)
        s_off = mon.update(5.0, 5.0, 75.0, disabled_cfg)
        self.assertEqual(s_off.should_notify, False)
        self.assertEqual(s_off.notified, False)
        self.assertEqual(s_off.idle_elapsed_seconds, 0.0)

        # Re-enabling starts counting from zero
        s_re = mon.update(5.0, 5.0, 80.0, enabled_cfg)
        self.assertEqual(s_re.should_notify, False)
        self.assertEqual(s_re.idle_elapsed_seconds, 0.0)


if __name__ == "__main__":
    unittest.main()
