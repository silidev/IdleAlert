"""Entry point for python -m idle_alert."""

from __future__ import annotations

import sys

from .tray import IdleAlertTrayApp


def main() -> int:
    return IdleAlertTrayApp().run()


if __name__ == "__main__":
    sys.exit(main())
