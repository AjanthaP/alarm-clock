"""Allows ``python -m alarm_clock ...``."""

import sys

from alarm_clock.cli.main import main

if __name__ == "__main__":
    sys.exit(main())
