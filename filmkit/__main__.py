"""Command-line entry point for Film Kit."""

import subprocess
import sys

from .commands import main
from .template import template_ignore as template_ignore

if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"filmkit: {error}")
