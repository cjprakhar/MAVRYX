"""Day 4, Stage 2: shock-probability estimator."""
from __future__ import annotations

import numpy as np
import pytest

from earlywarn.config import preset
from earlywarn.estimator import (FEATURE_NAMES, H, TRAIN_SEEDS, ShockProbabilityEstimator, dataset,
                                 features, fit_logistic, onset_labels, training_schedule)
from earlywarn.signals import generate_warnings
from environment.demand_generator import DemandConfig, Shock
from evaluation.scenarios import EVAL_SEEDS, TUNING_SEEDS, tuning


def test_seed_sets_are_disjoint():
    assert not set(TRAIN_SEEDS) & set(EVAL_SEEDS)
    assert not set(TRAIN_SEEDS) & set(TUNING_SEEDS)


def test_onset_labels():
    d = DemandConfig(horizon=30, shocks=(Shock("SPIKE", zones=("B",), start=10, duration=5, multiplier=3),))
    y = onset_labels(d)
    assert y[9, 1].tolist() == [1] * H                  # onset one step ahead
    assert y[4, 1].tolist() == [0] * (H - 1) + [1]      # onset exactly H ahead
    assert y[10:, 1].sum() == 0 and y[:, 0].sum() == 0


def test_features_are_causal():
    sig = generate_warnings(tuning().demand, 5, preset("moderate", 5))
    full = features(sig)
    for t in (0, 3, 57, 199):
        assert np.allclose(features(sig.observation(t))[-1], full[t])


def test_logistic_recovers_known_probabilities():
    rng = np.random.default_rng(0)
    X = np.column_stack([np.ones(40000), rng.standard_normal(40000)])
    true = np.array([-2.0, 1.5])
    y = (rng.random(40000) < 1 / (1 + np.exp(-X @ true))).astype(float)
    assert fit_logistic(X, y) == pytest.approx(true, abs=0.1)


@pytest.fixture(scope="module")
def fitted():
    cfg = preset("clean", 5)
    X, Y = dataset(cfg, range(2000, 2040))
    return cfg, X, Y, ShockProbabilityEstimator.fit(X, Y)


def test_output_in_unit_interval_monotone_and_deterministic(fitted):
    cfg, X, Y, est = fitted
    P = est.predict_features(X)
    assert P.shape == Y.shape and np.all((P >= 0) & (P <= 1)) and np.all(np.diff(P, axis=1) >= 0)
    assert np.all(est.time_to_onset(P) >= -1e-12)
    assert np.array_equal(ShockProbabilityEstimator.fit(X, Y).coef, est.coef)
    obs = generate_warnings(training_schedule(1).__class__(horizon=60), 1, cfg).observation(30)
    assert est.predict(obs).shape == (8, H)


def test_calibrated_on_fresh_synthetic_episodes(fitted):
    cfg, _, _, est = fitted
    Xv, Yv = dataset(cfg, range(3000, 3040))
    p, y = est.predict_features(Xv)[:, H - 1], Yv[:, H - 1]
    assert p.mean() == pytest.approx(y.mean(), abs=0.004)
    assert np.mean((p - y) ** 2) < np.mean((y.mean() - y) ** 2)          # beats a constant forecast
    hi = p > 0.2
    assert y[hi].mean() == pytest.approx(p[hi].mean(), abs=0.15)


def test_shape_validation():
    with pytest.raises(ValueError):
        ShockProbabilityEstimator(np.zeros((H, len(FEATURE_NAMES) + 1)))
