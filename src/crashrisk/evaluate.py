"""Metrics and figures for imbalanced binary classification.

Serious crashes are the minority class, so accuracy is misleading (predicting
'not serious' every time scores well). We report:
- ROC-AUC: ranking quality, insensitive to the base rate
- PR-AUC (average precision): ranking quality on the positive class; compare
  it to the base rate, not to 1.0
- Brier score: are the probabilities well calibrated?
- precision / recall / F1 at a threshold chosen on the VALIDATION set
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.figure import Figure  # object-oriented API: no GUI backend needed
from sklearn.calibration import calibration_curve
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    average_precision_score,
    brier_score_loss,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)


def pick_threshold(y_true: np.ndarray, proba: np.ndarray) -> float:
    """Threshold that maximises F1 on the given (validation) data.
    You could instead pick one for a target recall; say why in your write-up."""
    precision, recall, thresholds = precision_recall_curve(y_true, proba)
    f1 = 2 * precision * recall / np.clip(precision + recall, 1e-12, None)
    return float(thresholds[np.nanargmax(f1[:-1])])


def classification_metrics(y_true, proba, threshold: float) -> dict[str, float]:
    y_true = np.asarray(y_true)
    proba = np.asarray(proba)
    y_pred = (proba >= threshold).astype(int)
    two_classes = len(np.unique(y_true)) == 2
    return {
        "n": len(y_true),
        "base_rate": float(y_true.mean()),
        "roc_auc": float(roc_auc_score(y_true, proba)) if two_classes else float("nan"),
        "pr_auc": float(average_precision_score(y_true, proba)) if two_classes else float("nan"),
        "brier": float(brier_score_loss(y_true, proba)),
        "threshold": float(threshold),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "predicted_positive_rate": float(y_pred.mean()),
    }


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def plot_roc_pr(curves: dict[str, tuple[np.ndarray, np.ndarray]], path: Path, title: str) -> None:
    fig = Figure(figsize=(11, 4.5))
    ax1, ax2 = fig.subplots(1, 2)
    base_rate = None
    for name, (y, p) in curves.items():
        fpr, tpr, _ = roc_curve(y, p)
        ax1.plot(fpr, tpr, label=f"{name} (AUC {roc_auc_score(y, p):.3f})")
        base_rate = np.mean(y)
        if np.unique(p).size < 3:
            continue  # a constant predictor's PR "curve" is just the base-rate line below
        prec, rec, _ = precision_recall_curve(y, p)
        ax2.plot(rec, prec, label=f"{name} (AP {average_precision_score(y, p):.3f})")
    ax1.plot([0, 1], [0, 1], "k--", lw=0.8)
    ax1.set(xlabel="False positive rate", ylabel="True positive rate", title="ROC")
    if base_rate is not None:
        ax2.axhline(base_rate, color="k", ls="--", lw=0.8, label=f"base rate {base_rate:.3f}")
    ax2.set(xlabel="Recall", ylabel="Precision", title="Precision-recall")
    for ax in (ax1, ax2):
        ax.legend(fontsize=8, loc="best")
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path, dpi=150)


def plot_calibration(curves: dict[str, tuple[np.ndarray, np.ndarray]], path: Path, title: str) -> None:
    fig = Figure(figsize=(5.5, 5))
    ax = fig.subplots()
    for name, (y, p) in curves.items():
        if np.unique(p).size < 3:  # constant baseline has no curve to draw
            continue
        frac_pos, mean_pred = calibration_curve(y, p, n_bins=10, strategy="quantile")
        ax.plot(mean_pred, frac_pos, marker="o", label=name)
    ax.plot([0, 1], [0, 1], "k--", lw=0.8, label="perfectly calibrated")
    ax.set(xlabel="Predicted probability", ylabel="Observed fraction serious", title=title)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)


def plot_confusion(y, p, threshold: float, path: Path, title: str) -> None:
    fig = Figure(figsize=(4.5, 4))
    ax = fig.subplots()
    ConfusionMatrixDisplay.from_predictions(
        y, (np.asarray(p) >= threshold).astype(int),
        display_labels=["Other injury", "Fatal/serious"], ax=ax, colorbar=False,
    )
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(path, dpi=150)


def permutation_importances(
    model, X: pd.DataFrame, y: pd.Series, max_rows: int = 20_000, n_repeats: int = 5, seed: int = 0
) -> pd.DataFrame:
    """Drop in average precision when each feature is shuffled. Measured on raw
    input columns, so one-hot columns are scored as one feature."""
    if len(X) > max_rows:
        X = X.sample(max_rows, random_state=seed)
        y = y.loc[X.index]
    result = permutation_importance(
        model, X, y, scoring="average_precision", n_repeats=n_repeats, random_state=seed, n_jobs=1
    )
    return (
        pd.DataFrame(
            {"feature": X.columns, "importance": result.importances_mean, "std": result.importances_std}
        )
        .sort_values("importance", ascending=False)
        .reset_index(drop=True)
    )


def plot_importances(imp: pd.DataFrame, path: Path, title: str, top: int = 15) -> None:
    imp = imp.head(top).iloc[::-1]
    fig = Figure(figsize=(7, 0.35 * len(imp) + 1.2))
    ax = fig.subplots()
    ax.barh(imp["feature"], imp["importance"], xerr=imp["std"], color="#4C72B0")
    ax.set(xlabel="Drop in average precision when shuffled", title=title)
    fig.tight_layout()
    fig.savefig(path, dpi=150)


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------
def write_json(obj, path: Path) -> None:
    path.write_text(json.dumps(obj, indent=2, default=float))


def metrics_markdown(metrics: dict[str, dict[str, dict]], feature_set: str, split_info: dict) -> str:
    lines = [
        f"# Model results: `{feature_set}` features",
        "",
        (
            "Auto-generated by `crashrisk train`. Don't edit by hand; put your interpretation in "
            "`reports/findings.md`."
        ),
        "",
        "## Data splits (by crash year)",
        "",
        "| split | years | crashes | % fatal/serious |",
        "|---|---|---:|---:|",
    ]
    for name, info in split_info.items():
        lines.append(f"| {name} | {info['years']} | {info['n']:,} | {info['base_rate']:.1%} |")
    lines += [
        "",
        "## Test-set performance",
        "",
        "Threshold chosen on the validation set (max F1), then applied unchanged to test.",
        "",
        "| model | ROC-AUC | PR-AUC | Brier | precision | recall | F1 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for model, m in metrics.items():
        t = m["test"]
        lines.append(
            f"| {model} | {t['roc_auc']:.3f} | {t['pr_auc']:.3f} | {t['brier']:.4f} | "
            f"{t['precision']:.3f} | {t['recall']:.3f} | {t['f1']:.3f} |"
        )
    lines.append("")
    return "\n".join(lines)
