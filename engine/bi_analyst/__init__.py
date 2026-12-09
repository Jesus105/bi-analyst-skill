"""bi_analyst — Verified commercial, GTM, revenue & P&L analytics engine.

Provides mathematically closed bridges, Paasche + LY-centered ratio
decompositions, 2-layer P&L waterfalls with automatic reclassification
detection, silent-failure monitoring, and fail-closed HITL approval gates.
"""

from bi_analyst.approval_gate import (
    ActionProposal,
    ApprovalDecision,
    ApprovalDeniedError,
    ApprovalGate,
    ApprovalStatus,
    RiskTier,
)
from bi_analyst.bridges import (
    AbsoluteBridgeResult,
    AccelerationBridgeResult,
    ArrWaterfallResult,
    RatioDecompositionResult,
    ReconciliationError,
    absolute_bridge,
    acceleration_bridge,
    arr_waterfall,
    ratio_decomposition,
)
from bi_analyst.gtm_alerts import (
    ExpansionSignal,
    RenewalRiskAlert,
    UnfollowedCallAlert,
    detect_expansion_signals,
    detect_renewal_risks,
    detect_unfollowed_calls,
)
from bi_analyst.monitor import CheckResult, HealthReport, run_warehouse_health_checks
from bi_analyst.pnl import (
    PnlAnalysisResult,
    ReclassificationFlag,
    detect_reclassifications,
    pnl_two_layer_analysis,
    pnl_waterfall,
)

__all__ = [
    "AbsoluteBridgeResult",
    "AccelerationBridgeResult",
    "ActionProposal",
    "ApprovalDecision",
    "ApprovalDeniedError",
    "ApprovalGate",
    "ApprovalStatus",
    "ArrWaterfallResult",
    "CheckResult",
    "ExpansionSignal",
    "HealthReport",
    "PnlAnalysisResult",
    "RatioDecompositionResult",
    "ReclassificationFlag",
    "ReconciliationError",
    "RenewalRiskAlert",
    "RiskTier",
    "UnfollowedCallAlert",
    "absolute_bridge",
    "acceleration_bridge",
    "arr_waterfall",
    "detect_expansion_signals",
    "detect_reclassifications",
    "detect_renewal_risks",
    "detect_unfollowed_calls",
    "pnl_two_layer_analysis",
    "pnl_waterfall",
    "ratio_decomposition",
    "run_warehouse_health_checks",
]
