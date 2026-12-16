"""One-command setup: venv -> dependencies -> data check -> cleaning -> SQLite -> EDA/SQL -> training -> validation -> launch.

Usage:
    python scripts/setup_and_run.py                # full setup, then launch Streamlit
    python scripts/setup_and_run.py --no-launch    # setup only
Options: --skip-venv  (use the current interpreter)   --skip-install   --skip-train   --skip-eda
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv"


def venv_python() -> Path:
    return VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(cmd: list, step: str, fatal: bool = True) -> None:
    print(f"\n=== {step} ===\n$ {' '.join(map(str, cmd))}", flush=True)
    t0 = time.time()
    res = subprocess.run(cmd, cwd=ROOT)
    if res.returncode != 0 and not fatal:
        print(f"--- optional step failed (exit {res.returncode}); continuing", flush=True)
        return
    if res.returncode != 0:
        print(f"\nFAILED at step: {step} (exit code {res.returncode}).", flush=True)
        sys.exit(res.returncode)
    print(f"--- done in {time.time() - t0:.0f}s", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-launch", action="store_true")
    ap.add_argument("--skip-venv", action="store_true")
    ap.add_argument("--skip-install", action="store_true")
    ap.add_argument("--skip-train", action="store_true")
    ap.add_argument("--skip-eda", action="store_true")
    ap.add_argument("--only-env", action="store_true", help="create the venv and install dependencies, then stop")
    a = ap.parse_args()

    if sys.version_info < (3, 9):
        sys.exit("Python 3.9 or newer is required.")
    py = sys.executable
    if not a.skip_venv:
        if not venv_python().exists():
            print("=== 1/9 Creating virtual environment (.venv) ===", flush=True)
            venv.EnvBuilder(with_pip=True).create(VENV)
        py = str(venv_python())
    if not a.skip_install:
        run([py, "-m", "pip", "install", "--upgrade", "pip", "-q"], "2/9 Upgrade pip")
        run([py, "-m", "pip", "install", "-r", "requirements.txt", "-q"], "2/9 Install dependencies")

    if a.only_env:
        print("Environment ready.")
        return
    run([py, "-c", "import sys; sys.path.insert(0,'.'); from src.data_loader import check_raw_files; m=check_raw_files(); "
         "sys.exit('Missing raw files: %s (put the dataset Excel files in data/raw/)' % m) if m else print('All 10 raw dataset files found.')"],
        "3/9 Check dataset availability")
    run([py, "scripts/prepare_data.py"], "4-5/9 Clean data, build features, create SQLite database")
    if not a.skip_eda:
        run([py, "scripts/run_analysis.py", "pre"], "6/9 EDA figures and SQL query execution")
    if not a.skip_train:
        run([py, "scripts/train_models.py"], "7/9 Train regression, classification and recommendation models")
    run([py, "scripts/run_analysis.py", "post"], "8/9 Business insights and results summary")
    run([py, "scripts/build_notebook.py"], "8b/9 Build executed EDA notebook (optional)", fatal=False)
    run([py, "scripts/validate_artifacts.py"], "9/9 Validate artifacts")
    cmd = [py, "-m", "streamlit", "run", "app.py"]
    if a.no_launch:
        print("\nSetup complete. Launch the app with:\n  " + ("streamlit run app.py" if a.skip_venv else f"{py} -m streamlit run app.py"))
        return
    print("\n=== Launching Streamlit (Ctrl+C to stop) ===", flush=True)
    os.chdir(ROOT)
    subprocess.call(cmd)


if __name__ == "__main__":
    main()
