"""Idle-state tracking and edge-triggered notification logic."""

from __future__ import annotations

from dataclasses import dataclass

from .config import AlertConfig


@dataclass(frozen=True)
class MonitorStatus:
    """Immutable snapshot of the current monitor evaluation."""

    cpu_percent: float
    disk_percent: float
    idle_elapsed_seconds: float
    is_below_threshold: bool
    notified: bool
    should_notify: bool


class IdleMonitor:
    """Tracks continuous low-CPU and low-Disk-IO intervals."""

    def __init__(self) -> None:
        self._idle_since: float | None = None
        self._notified: bool = False

    @property
    def notified(self) -> bool:
        """Whether a notification has already fired for the current idle phase."""
        return self._notified

    def reset(self) -> None:
        """Clear the current idle timer and notification state."""
        self._idle_since = None
        self._notified = False

    def update(
        self,
        cpu_percent: float,
        disk_percent: float,
        now: float,
        config: AlertConfig,
    ) -> MonitorStatus:
        """Evaluate current metrics and return whether a notification should fire."""
        if not config.enabled:
            self.reset()
            return MonitorStatus(
                cpu_percent=cpu_percent,
                disk_percent=disk_percent,
                idle_elapsed_seconds=0.0,
                is_below_threshold=False,
                notified=False,
                should_notify=False,
            )

        below = (
            cpu_percent < config.cpu_max_percent
            and disk_percent < config.disk_max_percent
        )
        if not below:
            self.reset()
            return MonitorStatus(
                cpu_percent=cpu_percent,
                disk_percent=disk_percent,
                idle_elapsed_seconds=0.0,
                is_below_threshold=False,
                notified=False,
                should_notify=False,
            )

        if self._idle_since is None:
            self._idle_since = now

        elapsed = max(0.0, now - self._idle_since)
        should_notify = False
        if elapsed >= config.duration_seconds and not self._notified:
            self._notified = True
            should_notify = True

        return MonitorStatus(
            cpu_percent=cpu_percent,
            disk_percent=disk_percent,
            idle_elapsed_seconds=elapsed,
            is_below_threshold=True,
            notified=self._notified,
            should_notify=should_notify,
        )
