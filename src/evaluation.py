"""Metrics and plotting helpers (matplotlib, headless-safe)."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score, f1_score, mean_absolute_error,
                             mean_squared_error, precision_score, r2_score, recall_score)

from .config import FIG_DIR, METRICS_DIR

PALETTE = ["#0B6E4F", "#F4A259", "#2E86AB", "#C44536", "#7B6D8D", "#3D5A80"]


def save_json(obj, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")


def load_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def regression_metrics(y_true, y_pred) -> dict:
    mse = mean_squared_error(y_true, y_pred)
    return {"MAE": float(mean_absolute_error(y_true, y_pred)), "MSE": float(mse),
            "RMSE": float(np.sqrt(mse)), "R2": float(r2_score(y_true, y_pred))}


def classification_metrics(y_true, y_pred) -> dict:
    return {"Accuracy": float(accuracy_score(y_true, y_pred)),
            "Precision_macro": float(precision_score(y_true, y_pred, average="macro", zero_division=0)),
            "Recall_macro": float(recall_score(y_true, y_pred, average="macro", zero_division=0)),
            "F1_macro": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
            "F1_weighted": float(f1_score(y_true, y_pred, average="weighted", zero_division=0))}


def _style():
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                         "grid.alpha": .25, "figure.dpi": 110, "font.size": 10})


def plot_actual_vs_pred(y_true, y_pred, title: str, path: Path) -> None:
    _style()
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    rng = np.random.RandomState(0)
    jit = rng.uniform(-.12, .12, len(y_true))
    ax[0].scatter(np.asarray(y_true) + jit, y_pred, s=5, alpha=.25, color=PALETTE[0])
    ax[0].plot([1, 5], [1, 5], "--", color=PALETTE[3], label="perfect prediction")
    ax[0].set(xlabel="Actual rating (jittered)", ylabel="Predicted rating", title=f"Actual vs predicted - {title}")
    ax[0].legend()
    resid = np.asarray(y_true) - np.asarray(y_pred)
    ax[1].hist(resid, bins=40, color=PALETTE[2], alpha=.85)
    ax[1].axvline(0, color=PALETTE[3], ls="--")
    ax[1].set(xlabel="Residual (actual - predicted)", ylabel="Count",
              title=f"Residuals (mean {resid.mean():.3f}, sd {resid.std():.3f})")
    fig.tight_layout(); path.parent.mkdir(parents=True, exist_ok=True); fig.savefig(path); plt.close(fig)


def plot_residual_by_actual(y_true, y_pred, title: str, path: Path) -> None:
    _style()
    df = pd.DataFrame({"actual": np.asarray(y_true), "resid": np.asarray(y_true) - np.asarray(y_pred)})
    fig, ax = plt.subplots(figsize=(6.5, 4))
    df.boxplot(column="resid", by="actual", ax=ax, grid=False)
    ax.axhline(0, color=PALETTE[3], ls="--")
    ax.set(xlabel="Actual rating", ylabel="Residual", title=f"Residuals by actual rating - {title}")
    fig.suptitle(""); fig.tight_layout(); fig.savefig(path); plt.close(fig)


def plot_confusion(cm, labels, title: str, path: Path) -> None:
    _style()
    fig, ax = plt.subplots(figsize=(6, 5))
    ConfusionMatrixDisplay(np.asarray(cm), display_labels=labels).plot(ax=ax, cmap="YlGn", colorbar=False, values_format="d")
    ax.grid(False); ax.set_title(title); fig.tight_layout(); fig.savefig(path); plt.close(fig)


def plot_importance(names, values, title: str, path: Path, top: int = 15) -> None:
    _style()
    s = pd.Series(values, index=names).sort_values(ascending=False).head(top)[::-1]
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.barh(s.index, s.values, color=PALETTE[0])
    ax.set(title=title, xlabel="Importance")
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def plot_model_comparison(df: pd.DataFrame, metric: str, title: str, path: Path, lower_better=False) -> None:
    _style()
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    ax.bar(df["model"], df[metric], color=PALETTE[: len(df)])
    ax.set(title=title, ylabel=metric + (" (lower is better)" if lower_better else ""))
    for i, v in enumerate(df[metric]):
        ax.text(i, v, f"{v:.3f}", ha="center", va="bottom")
    fig.tight_layout(); fig.savefig(path); plt.close(fig)
