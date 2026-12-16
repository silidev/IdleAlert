"""Entry point for python -m idle_alert."""

from __future__ import annotations

import sys

from .oneshot import parse_cli_args, run_oneshot_fullscreen
from .tray import IdleAlertTrayApp


def main() -> int:
    options = parse_cli_args(sys.argv[1:])
    if options.once_fullscreen:
        return run_oneshot_fullscreen(options)
    return IdleAlertTrayApp().run()


if __name__ == "__main__":
    sys.exit(main())
