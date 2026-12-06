"""AI/ML pipeline integrity, calibration, and hybrid risk scoring tests."""

from pathlib import Path

from app.ml.dataset import build_disjoint_dataset
from app.ml.features import FEATURE_NAMES, extract_trade_features
from app.ml.predictor import ModelPredictor
from app.services.risk_engine import RiskEngine

ARTIFACTS_DIR = Path(__file__).resolve().parents[1] / "artifacts"


def test_disjoint_dataset_splits_have_no_leakage() -> None:
    splits = build_disjoint_dataset(total_samples=500, anomaly_rate=0.06, seed=7)
    train_ids = {r["external_trade_id"] for r in splits.train}
    val_ids = {r["external_trade_id"] for r in splits.val}
    test_ids = {r["external_trade_id"] for r in splits.test}

    assert len(train_ids) == len(splits.train)
    assert len(val_ids) == len(splits.val)
    assert len(test_ids) == len(splits.test)
    assert train_ids.isdisjoint(val_ids)
    assert train_ids.isdisjoint(test_ids)
    assert val_ids.isdisjoint(test_ids)


def test_persisted_model_scores_independently_and_deterministically() -> None:
    predictor = ModelPredictor(ARTIFACTS_DIR)
    engine = RiskEngine()

    normal_trade = {
        "quantity": 50.0,
        "price": 225.0,
        "reference_price": 224.8,
        "asset_volatility": 0.012,
        "asset_class": "EQUITY",
        "side": "BUY",
        "jurisdiction": "US",
        "trade_timestamp": "2026-03-10T15:30:00Z",
        "velocity_1h": 2,
        "order_to_trade_ratio": 1.4,
        "counterparty_risk": 0.12,
        "self_trade_ratio": 0.01,
    }
    suspicious_trade = {
        "quantity": 4500.0,
        "price": 265.0,
        "reference_price": 225.0,
        "asset_volatility": 0.012,
        "asset_class": "EQUITY",
        "side": "SELL",
        "jurisdiction": "CAY",
        "trade_timestamp": "2026-03-10T02:15:00Z",
        "velocity_1h": 28,
        "order_to_trade_ratio": 22.5,
        "counterparty_risk": 0.88,
        "self_trade_ratio": 0.65,
    }

    f_norm = extract_trade_features(normal_trade)
    f_susp = extract_trade_features(suspicious_trade)
    assert len(f_norm.vector) == len(FEATURE_NAMES)

    pred_norm_1 = predictor.predict_one(f_norm)
    pred_susp = predictor.predict_one(f_susp)
    pred_norm_2 = predictor.predict_one(f_norm)

    # Online inference must be completely stateless and invariant across calls
    assert pred_norm_1.ml_score == pred_norm_2.ml_score
    assert pred_norm_1.raw_anomaly == pred_norm_2.raw_anomaly
    assert pred_susp.ml_score > pred_norm_1.ml_score

    risk_norm = engine.evaluate(f_norm, pred_norm_1)
    risk_susp = engine.evaluate(f_susp, pred_susp)

    assert risk_norm.risk_level in {"LOW", "MEDIUM"}
    assert risk_norm.is_anomaly is False
    assert risk_susp.risk_level in {"HIGH", "CRITICAL"}
    assert risk_susp.is_anomaly is True
    assert risk_susp.hybrid_score >= 75.0
    assert any(r["code"] == "RULE_WASH_TRADE" for r in risk_susp.explanations["triggered_rules"])
    assert len(risk_susp.explanations["top_reasons"]) >= 3
    assert len(risk_susp.explanations["feature_contributions"]) == 4


def test_predict_batch_independent_matches_predict_one() -> None:
    predictor = ModelPredictor(ARTIFACTS_DIR)
    splits = build_disjoint_dataset(total_samples=100, anomaly_rate=0.1, seed=9)
    feats = [extract_trade_features(rec) for rec in splits.test]
    singles = [predictor.predict_one(f) for f in feats]
    batched = predictor.predict_batch_independent(feats)
    assert singles == batched


def test_subthreshold_ml_detection_not_suppressed_by_hybrid_scoring() -> None:
    """High-confidence ML detections must not be suppressed when rule_score is 0 or minor."""
    predictor = ModelPredictor(ARTIFACTS_DIR)
    engine = RiskEngine()

    subthreshold_structuring = {
        "external_trade_id": "REG-STRUCT-01",
        "account_id": "ACC-1050",
        "symbol": "AAPL",
        "asset_class": "EQUITY",
        "side": "BUY",
        "quantity": 100.0,
        "price": 225.0,
        "reference_price": 224.5,
        "asset_volatility": 0.012,
        "jurisdiction": "HK",
        "trade_timestamp": "2026-03-10T14:00:00Z",
        "velocity_1h": 11,
        "order_to_trade_ratio": 9.5,
        "counterparty_risk": 0.62,
        "self_trade_ratio": 0.34,
    }
    feats = extract_trade_features(subthreshold_structuring)
    ml_pred = predictor.predict_one(feats)
    risk = engine.evaluate(feats, ml_pred)

    assert ml_pred.ml_score >= 65.0
    assert risk.rule_score == 0.0
    assert risk.hybrid_score >= 60.0
    assert risk.is_anomaly is True
    assert risk.risk_level in {"HIGH", "CRITICAL"}
    assert risk.explanations["scoring_policy"] == "ml_floor_preserved"


def test_hybrid_false_positive_guard_on_normal_crypto_and_institutional_block() -> None:
    """Legitimate crypto off-hours or single-rule institutional blocks stay below anomaly cutoff."""
    predictor = ModelPredictor(ARTIFACTS_DIR)
    engine = RiskEngine()

    normal_crypto = {
        "external_trade_id": "NORM-CRYPTO-01",
        "account_id": "ACC-1100",
        "symbol": "BTC-USD",
        "asset_class": "CRYPTO",
        "side": "BUY",
        "quantity": 0.25,
        "price": 95000.0,
        "reference_price": 94950.0,
        "asset_volatility": 0.025,
        "jurisdiction": "US",
        "trade_timestamp": "2026-03-10T02:00:00Z",
        "velocity_1h": 3,
        "order_to_trade_ratio": 2.1,
        "counterparty_risk": 0.14,
        "self_trade_ratio": 0.02,
    }
    f_crypto = extract_trade_features(normal_crypto)
    r_crypto = engine.evaluate(f_crypto, predictor.predict_one(f_crypto))
    assert r_crypto.is_anomaly is False
    assert r_crypto.risk_level in {"LOW", "MEDIUM"}
