import pytest

from crashrisk import config
from crashrisk.features import all_features, feature_columns, load_model_table, make_xy, temporal_split


@pytest.mark.parametrize("feature_set", list(config.FEATURE_SETS))
def test_no_leakage_columns_in_any_feature_set(feature_set):
    cols = feature_columns(feature_set)
    assert not {c.lower() for c in all_features(cols)} & config.LEAKAGE_COLUMNS


def test_leakage_guard_raises(monkeypatch):
    bad = {"numeric": ["no_persons_killed"], "binary": [], "categorical": []}
    monkeypatch.setitem(config.FEATURE_SETS, "bad", bad)
    with pytest.raises(ValueError, match="Leakage"):
        feature_columns("bad")


def test_temporal_split_is_disjoint_and_ordered(db_path):
    df = load_model_table(db_path)
    parts = temporal_split(df)
    assert sum(len(p) for p in parts.values()) == len(df)
    assert parts["train"]["year"].max() < parts["valid"]["year"].min()
    assert parts["valid"]["year"].max() < parts["test"]["year"].min()


def test_make_xy_shapes_and_types(db_path):
    df = load_model_table(db_path)
    data = make_xy(df)
    cols = feature_columns()
    for X, y in data.values():
        assert list(X.columns) == all_features(cols)
        assert len(X) == len(y)
        assert set(y.unique()) <= {0, 1}
        assert X[cols["binary"]].isin([0, 1]).all().all()
        assert not X[cols["categorical"]].isna().any().any()
