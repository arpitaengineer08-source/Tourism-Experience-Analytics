"""Checks that every required artifact exists and loads. Exit code 1 on failure."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import REQUIRED_ARTIFACTS, ROOT  # noqa: E402


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in REQUIRED_ARTIFACTS if not p.exists()]
    if missing:
        print("MISSING ARTIFACTS:\n  " + "\n  ".join(missing))
        return 1
    from src.inference import load_models, version_warning
    m = load_models()
    assert {"regression", "classification", "recommender"} <= set(m)
    w = version_warning()
    if w:
        print("WARNING:", w)
    print(f"All {len(REQUIRED_ARTIFACTS)} required artifacts exist and models load correctly.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
