import json

from crashrisk.query import export_all, list_queries, run_query
from crashrisk.train import train


def test_train_end_to_end(db_path, tmp_path):
    summary = train(
        db_path=db_path, reports_dir=tmp_path / "reports", models_dir=tmp_path / "models",
        quick=True, verbose=False,
    )
    m = summary["metrics"]
    # The fake data has a planted signal, so real models must beat the baseline.
    assert m["logistic_regression"]["test"]["roc_auc"] > 0.6
    assert m["logistic_regression"]["test"]["pr_auc"] > m["baseline_prior"]["test"]["pr_auc"]
    assert (tmp_path / "reports" / "metrics_pre_crash.json").exists()
    assert json.loads((tmp_path / "reports" / "metrics_pre_crash.json").read_text())["best_model"]
    assert len(list((tmp_path / "models").glob("*.joblib"))) == 3
    assert len(list((tmp_path / "reports" / "figures").glob("*.png"))) == 4


def test_every_analysis_query_runs(db_path):
    for q in list_queries():
        df = run_query(q, db_path)
        assert len(df) > 0, q.name


def test_export(db_path, tmp_path):
    written = export_all(db_path, tmp_path)
    assert (tmp_path / "crashes.csv") in written
