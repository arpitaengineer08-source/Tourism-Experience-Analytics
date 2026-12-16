"""Raw Excel loading with clear errors when files are missing."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import RAW_DIR, RAW_FILES


def check_raw_files(raw_dir: Path = RAW_DIR) -> list[str]:
    """Return the list of missing raw files (empty list means all present)."""
    return [rel for rel in RAW_FILES.values() if not (raw_dir / rel).exists()]


def load_raw(raw_dir: Path = RAW_DIR) -> dict[str, pd.DataFrame]:
    missing = check_raw_files(raw_dir)
    if missing:
        raise FileNotFoundError(
            f"Missing raw dataset files in {raw_dir}: {missing}. "
            "Place the Tourism Dataset Excel files inside data/raw/ (see README)."
        )
    return {key: pd.read_excel(raw_dir / rel) for key, rel in RAW_FILES.items()}
