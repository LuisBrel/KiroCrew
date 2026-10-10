"""Worker entry point: ``python -B -m content run <job_id>`` from backend/."""
import sys

from .runner import main

raise SystemExit(main(sys.argv[1:]))
