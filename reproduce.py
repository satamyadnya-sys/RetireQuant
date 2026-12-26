"""Run the V3 research scripts in a new directory; preserve saved baseline."""
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parent
SCRIPTS = ["retire_sim.py", "run_phase3.py", "run_phase4.py",
           "run_phase5.py", "make_charts.py", "test_model.py"]
STAGES = ["test_model.py", *SCRIPTS[1:-1]]

def flatten_results(obj, path=()):
    rows = []
    if isinstance(obj, dict):
        metrics = {k: v for k, v in obj.items() if not isinstance(v, dict)}
        if metrics:
            row = {f"Level_{i+1}": value for i, value in enumerate(path)}
            row.update(metrics)
            rows.append(row)
        for key, value in obj.items():
            if isinstance(value, dict):
                rows.extend(flatten_results(value, path + (key,)))
    return rows

def export_phase5(directory):
    # Same export approach as the original Google Colab notebook.
    import pandas as pd
    data = json.loads((directory / "phase5.json").read_text())
    pd.DataFrame(flatten_results(data)).to_csv(
        directory / "retirement_phase5_improvements.csv", index=False)
    with pd.ExcelWriter(directory / "retirement_phase5_complete.xlsx",
                        engine="openpyxl") as writer:
        for category, results in data.items():
            pd.DataFrame(flatten_results(results)).to_excel(
                writer, sheet_name=category[:31], index=False)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=None,
                        help="New or empty directory for regenerated files")
    parser.add_argument("--prepare-only", action="store_true",
                        help="Copy source files only; do not run simulations")
    args = parser.parse_args()
    out = (args.output or ROOT / "reproduced" /
           datetime.now().strftime("%Y%m%d_%H%M%S")).resolve()
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        parser.error("Output must be a new or empty directory.")
    out.mkdir(parents=True, exist_ok=True)
    for name in SCRIPTS:
        shutil.copyfile(ROOT / "src" / name, out / name)
    if args.prepare_only:
        print(f"Prepared {out}; no simulations executed.")
        return
    env = dict(os.environ, MPLBACKEND="Agg")
    for script in STAGES:
        print(f"Running {script}", flush=True)
        subprocess.run([sys.executable, script], cwd=out, env=env, check=True)
    export_phase5(out)
    print(f"Completed. Results and images: {out}")

if __name__ == "__main__":
    main()
