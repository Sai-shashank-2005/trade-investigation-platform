"""Hybrid AI + deterministic rule risk scoring and explanation service."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.ml.features import HIGH_RISK_JURISDICTIONS, TradeFeatures
from app.ml.predictor import MLPrediction


@dataclass(frozen=True)
class TriggeredRule:
    """A deterministic surveillance rule triggered for a trade."""

    code: str
    severity: str
    weight: float
    message: str


@dataclass(frozen=True)
class RiskAssessment:
    """Final explainable risk output for a single trade."""

    ml_score: float
    rule_score: float
    hybrid_score: float
    risk_level: str
    is_anomaly: bool
    model_version: str
    explanations: dict[str, Any]


FEATURE_LABELS = {
    "log_notional": "Trade notional size",
    "log_quantity": "Order quantity",
    "price_deviation_pct": "Price deviation from reference",
    "off_hours_score": "Off-hours execution timing",
    "velocity_1h": "1-hour account trade velocity",
    "order_to_trade_ratio": "Order-to-trade ratio",
    "counterparty_risk": "Counterparty risk score",
    "cross_border_flag": "Cross-border routing",
    "self_trade_ratio": "Self-trade / wash ratio",
    "volatility_zscore": "Volatility-adjusted price move",
}


class RiskEngine:
    """Combines calibrated ML anomaly score, deterministic rules, and context calibration."""

    def evaluate(self, features: TradeFeatures, ml_pred: MLPrediction) -> RiskAssessment:
        """Produce deterministic, explainable hybrid risk assessment for one trade."""
        f = features.by_name
        rules: list[TriggeredRule] = []

        if features.notional_value >= 1_000_000.0:
            rules.append(
                TriggeredRule(
                    code="RULE_EXTREME_NOTIONAL",
                    severity="HIGH",
                    weight=36.0,
                    message=(
                        f"Extreme trade notional (${features.notional_value:,.2f} >= $1,000,000)"
                    ),
                )
            )
        elif features.notional_value >= 250_000.0:
            rules.append(
                TriggeredRule(
                    code="RULE_ELEVATED_NOTIONAL",
                    severity="MEDIUM",
                    weight=18.0,
                    message=(
                        f"Elevated trade notional (${features.notional_value:,.2f} >= $250,000)"
                    ),
                )
            )

        if f["price_deviation_pct"] >= 5.0:
            rules.append(
                TriggeredRule(
                    code="RULE_PRICE_DEVIATION",
                    severity="HIGH",
                    weight=30.0,
                    message=(
                        f"Off-market price deviation ({f['price_deviation_pct']:.2f}% from ref)"
                    ),
                )
            )

        if f["velocity_1h"] >= 15.0:
            rules.append(
                TriggeredRule(
                    code="RULE_VELOCITY_BURST",
                    severity="HIGH",
                    weight=26.0,
                    message=f"High 1h execution velocity ({int(f['velocity_1h'])} trades/hr)",
                )
            )

        if f["order_to_trade_ratio"] >= 12.0:
            rules.append(
                TriggeredRule(
                    code="RULE_SPOOFING_OTT",
                    severity="HIGH",
                    weight=32.0,
                    message=f"Excessive order-to-trade ratio ({f['order_to_trade_ratio']:.1f}x)",
                )
            )

        if f["self_trade_ratio"] >= 0.40:
            rules.append(
                TriggeredRule(
                    code="RULE_WASH_TRADE",
                    severity="CRITICAL",
                    weight=44.0,
                    message=(
                        f"Potential wash/self-trade activity (ratio {f['self_trade_ratio']:.2f})"
                    ),
                )
            )

        if features.jurisdiction in HIGH_RISK_JURISDICTIONS or f["counterparty_risk"] >= 0.70:
            rules.append(
                TriggeredRule(
                    code="RULE_HIGH_RISK_COUNTERPARTY",
                    severity="HIGH",
                    weight=28.0,
                    message=(
                        f"High-risk jurisdiction/counterparty ({features.jurisdiction}, "
                        f"risk {f['counterparty_risk']:.2f})"
                    ),
                )
            )

        if features.is_off_hours and features.notional_value >= 100_000.0:
            rules.append(
                TriggeredRule(
                    code="RULE_OFF_HOURS_BLOCK",
                    severity="MEDIUM",
                    weight=20.0,
                    message="Large block executed outside core liquidity hours",
                )
            )

        rule_score = min(100.0, round(sum(r.weight for r in rules), 2))

        # Context calibration based on asset class liquidity profile
        context_multiplier = 1.0
        if features.asset_class == "CRYPTO" and not rules:
            # Crypto has higher volatility; dampen slightly below threshold
            context_multiplier = 0.93 if ml_pred.ml_score >= 62.0 else 0.90
        elif features.jurisdiction in HIGH_RISK_JURISDICTIONS and len(rules) >= 2:
            context_multiplier = 1.10

        blended = (0.55 * ml_pred.ml_score + 0.45 * rule_score) * context_multiplier

        # Ensure severe deterministic multi-signal findings aren't diluted below HIGH
        if any(r.severity == "CRITICAL" for r in rules) or len(rules) >= 3:
            blended = max(blended, 75.0)
        elif len(rules) >= 2:
            blended = max(blended, 62.0)

        # Preserve strong calibrated ML detections when rules do not fire or only weak rules fire.
        # Cutoff 65.0 + 0.95 crypto guard selected strictly on val splits.
        effective_ml = ml_pred.ml_score * (
            0.95 if (features.asset_class == "CRYPTO" and not rules) else 1.0
        )
        ml_floor = effective_ml if effective_ml >= 65.0 else 0.0
        hybrid_score = round(min(100.0, max(0.0, blended, ml_floor)), 2)

        if hybrid_score >= 85.0:
            risk_level = "CRITICAL"
        elif hybrid_score >= 65.0:
            risk_level = "HIGH"
        elif hybrid_score >= 35.0:
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"

        is_anomaly = hybrid_score >= 60.0

        # Feature contributions sorted by absolute z-score
        sorted_z = sorted(
            ml_pred.feature_zscores.items(),
            key=lambda kv: abs(kv[1]),
            reverse=True,
        )
        feature_contributions = [
            {
                "feature": name,
                "label": FEATURE_LABELS.get(name, name),
                "value": round(f[name], 4),
                "zscore": z,
            }
            for name, z in sorted_z[:4]
        ]

        top_reasons: list[str] = [r.message for r in rules]
        for contrib in feature_contributions:
            if abs(contrib["zscore"]) >= 2.0 and len(top_reasons) < 6:
                top_reasons.append(
                    f"Statistical outlier in {contrib['label']} (z={contrib['zscore']:+.2f})"
                )
        if not top_reasons and ml_floor > 0.0:
            top_reasons.append(
                f"Multivariate Isolation Forest anomaly (ML score {ml_pred.ml_score:.1f}/100)"
            )
        if not top_reasons:
            top_reasons.append("Trade parameters remain within normal baseline distribution.")

        scoring_mode = (
            "ml_floor_preserved"
            if ml_floor > blended
            else ("hybrid_blend" if rules else "ml_contextual")
        )
        summary = (
            f"{risk_level} risk (hybrid {hybrid_score:.1f}/100: ML {ml_pred.ml_score:.1f}, "
            f"Rules {rule_score:.1f}, {len(rules)} rule(s) triggered)"
        )

        return RiskAssessment(
            ml_score=ml_pred.ml_score,
            rule_score=rule_score,
            hybrid_score=hybrid_score,
            risk_level=risk_level,
            is_anomaly=is_anomaly,
            model_version=ml_pred.model_version,
            explanations={
                "summary": summary,
                "scoring_policy": scoring_mode,
                "top_reasons": top_reasons,
                "triggered_rules": [
                    {
                        "code": r.code,
                        "severity": r.severity,
                        "weight": r.weight,
                        "message": r.message,
                    }
                    for r in rules
                ],
                "feature_contributions": feature_contributions,
                "context_multiplier": context_multiplier,
            },
        )
