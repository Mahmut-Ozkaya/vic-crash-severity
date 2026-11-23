"""Train every model in models.MODELS on one feature set, evaluate on the
held-out years, and write metrics, figures and fitted models to disk."""

from __future__ import annotations

from pathlib import Path

import joblib

from crashrisk import config, evaluate
from crashrisk.features import load_model_table, make_xy
from crashrisk.models import MODELS


def _years_label(lo, hi) -> str:
    return f"{lo or '...'}-{hi or '...'}"


def train(
    feature_set: str = config.DEFAULT_FEATURE_SET,
    db_path: Path = config.DB_PATH,
    reports_dir: Path = config.REPORTS_DIR,
    models_dir: Path = config.MODELS_DIR,
    quick: bool = False,
    verbose: bool = True,
) -> dict:
    figures_dir = reports_dir / "figures"
    for d in (reports_dir, figures_dir, models_dir):
        d.mkdir(parents=True, exist_ok=True)

    df = load_model_table(db_path)
    data = make_xy(df, feature_set)
    (X_tr, y_tr), (X_va, y_va), (X_te, y_te) = data["train"], data["valid"], data["test"]

    split_info = {
        name: {"years": _years_label(*config.SPLIT_YEARS[name]), "n": len(y), "base_rate": float(y.mean())}
        for name, (_, y) in data.items()
    }
    if verbose:
        for name, info in split_info.items():
            print(f"  {name:<5} {info['years']:<11} {info['n']:>8,} crashes  {info['base_rate']:.1%} serious")

    metrics, test_curves, fitted = {}, {}, {}
    for name, factory in MODELS.items():
        model = factory(config.FEATURE_SETS[feature_set], quick=quick)
        model.fit(X_tr, y_tr)
        p_va = model.predict_proba(X_va)[:, 1]
        p_te = model.predict_proba(X_te)[:, 1]
        threshold = evaluate.pick_threshold(y_va.to_numpy(), p_va)
        metrics[name] = {
            "valid": evaluate.classification_metrics(y_va, p_va, threshold),
            "test": evaluate.classification_metrics(y_te, p_te, threshold),
        }
        test_curves[name] = (y_te.to_numpy(), p_te)
        fitted[name] = model
        joblib.dump(model, models_dir / f"{feature_set}__{name}.joblib")
        if verbose:
            t = metrics[name]["test"]
            print(f"  {name:<20} test ROC-AUC {t['roc_auc']:.3f}  PR-AUC {t['pr_auc']:.3f}  F1 {t['f1']:.3f}")

    # Pick the best model on VALIDATION PR-AUC. The test set is only for reporting.
    candidates = {k: v for k, v in metrics.items() if k != "baseline_prior"}
    best = max(candidates, key=lambda k: candidates[k]["valid"]["pr_auc"])

    tag = feature_set
    evaluate.plot_roc_pr(test_curves, figures_dir / f"{tag}_roc_pr.png", f"Test set ({tag} features)")
    evaluate.plot_calibration(test_curves, figures_dir / f"{tag}_calibration.png", f"Calibration ({tag})")
    y_best, p_best = test_curves[best]
    evaluate.plot_confusion(
        y_best, p_best, metrics[best]["test"]["threshold"],
        figures_dir / f"{tag}_confusion_{best}.png", f"{best} (test)",
    )
    imp = evaluate.permutation_importances(
        fitted[best], X_va, y_va, max_rows=5_000 if quick else 20_000, n_repeats=2 if quick else 5
    )
    imp.to_csv(reports_dir / f"{tag}_importance_{best}.csv", index=False)
    evaluate.plot_importances(imp, figures_dir / f"{tag}_importance_{best}.png", f"What drives severity? ({best})")

    summary = {"feature_set": feature_set, "best_model": best, "splits": split_info, "metrics": metrics}
    evaluate.write_json(summary, reports_dir / f"metrics_{tag}.json")
    (reports_dir / f"model_results_{tag}.md").write_text(
        evaluate.metrics_markdown(metrics, feature_set, split_info)
    )
    if verbose:
        print(f"  best on validation: {best}. Reports in {reports_dir}")
    return summary
