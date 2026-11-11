from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from yiwu_arrivals import ArrivalSnapshot


def refresh_arrivals() -> ArrivalSnapshot:
    script = Path(__file__).resolve().parents[4] / "automate-yiwu/refresh_arrivals.py"
    with tempfile.TemporaryDirectory(prefix="yiwu-arrival-") as directory:
        report = Path(directory) / "report.json"
        subprocess.run([sys.executable, str(script), "--report-output", str(report)],
                       cwd=script.parent, check=True, timeout=960)
        return ArrivalSnapshot.from_report(json.loads(report.read_text()))
