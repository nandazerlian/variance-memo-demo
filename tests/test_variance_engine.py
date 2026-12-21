"""Automated tests for clean-room variance & Price/Volume decomposition engine."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from variance_engine import OpexLine, RegionLine, compute_variance_mart


def test_reconciliation_and_price_volume_additivity() -> None:
    mart = compute_variance_mart()
    assert mart["audit"]["status"] == "PASS"
    assert mart["audit"]["region_recon_diff"] < 1e-4
    assert mart["audit"]["price_volume_decomp_diff"] < 1e-4
    for r in mart["regional_revenue"]:
        assert abs((r["vol_var_b"] + r["price_var_b"]) - r["var_abs_b"]) < 1e-3


def test_anomaly_detection_triggers_correctly() -> None:
    regs = [
        RegionLine("Steady", 100.0, 101.0, 1.0, 1.0),     # +1.0B / +1% -> IN_BAND
        RegionLine("Spike", 100.0, 112.0, 1.0, 1.0),      # +12.0B / +12% -> ANOMALY
    ]
    ox = [
        OpexLine("Normal", 10.0, 10.2, "OK"),
        OpexLine("Overrun", 20.0, 26.0, "High freight"),  # +6.0B / +30% -> ANOMALY
    ]
    mart = compute_variance_mart(regs, ox)
    assert mart["regional_revenue"][0]["status_flag"] == "IN_BAND"
    assert mart["regional_revenue"][1]["status_flag"] == "ANOMALY"
    assert mart["opex_variance"][0]["status_flag"] == "IN_BAND"
    assert mart["opex_variance"][1]["status_flag"] == "ANOMALY"
    assert mart["consolidated"]["anomaly_count"] == 2


def test_generated_outputs_exist_and_nonempty() -> None:
    for rel in ["output/variance_mart.json", "output/NSFT_Q4_Variance_Memo.md", "output/NSFT_Q4_Variance_Memo.html"]:
        p = REPO_ROOT / rel
        assert p.exists(), f"Missing {p}"
        assert p.stat().st_size > 400
