r"""Deterministic Q4 Budget vs Actual variance & Price/Volume decomposition engine.

100% synthetic demonstration data for fictional company:
    PT Nusantara Sejahtera Fiktif Tbk (NSFT)

Guarantees exact additivity:
  - Price Variance + Volume Variance == Total Revenue Variance (diff < 0.001)
  - Sum(Regional Revenue Variance) == Consolidated Revenue Variance (diff < 0.001)
  - Automated anomaly flagging for |var_pct| >= 5.0% OR |var_abs| >= 5.0 IDR B
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any

ANOMALY_PCT_THRESHOLD = 5.0
ANOMALY_ABS_THRESHOLD = 5.0  # IDR Billions


@dataclass(frozen=True)
class RegionLine:
    region: str
    bud_vol_k: float     # Budgeted volume (thousand cartons)
    act_vol_k: float     # Actual volume (thousand cartons)
    bud_price_m: float   # Budgeted ASP (IDR Millions per thousand cartons = IDR B / k-carton)
    act_price_m: float   # Actual ASP


@dataclass(frozen=True)
class OpexLine:
    account: str
    budget_b: float      # Budget (IDR Billions)
    actual_b: float      # Actual (IDR Billions)
    driver_note: str


Q4_REGIONS: list[RegionLine] = [
    RegionLine("Jabodetabek", 210.0, 218.5, 0.92, 0.935),
    RegionLine("Jawa Barat", 132.0, 127.0, 0.89, 0.885),
    RegionLine("Jawa Tengah", 94.0, 99.0, 0.84, 0.855),
    RegionLine("Jawa Timur", 118.0, 110.5, 0.86, 0.845),
    RegionLine("Luar Jawa", 76.0, 86.2, 0.95, 0.975),
]

Q4_OPEX: list[OpexLine] = [
    OpexLine("Cold-Chain Logistics & Fuel", 44.0, 48.9, "Higher diesel & peak-season spot freight"),
    OpexLine("Warehouse & Utilities", 21.5, 22.1, "Minor seasonal electricity overrun"),
    OpexLine("Sales & Trade Promotions", 18.0, 16.4, "Disciplined discount reallocation"),
    OpexLine("Personnel & Field Ops", 29.0, 29.4, "Within approved hiring plan"),
    OpexLine("IT & Systems Maintenance", 6.2, 6.0, "Favorable vendor renewal"),
    OpexLine("G&A / Corporate Overhead", 9.8, 10.9, "One-off audit & compliance accrual"),
]


def r3(val: float) -> float:
    return round(float(val), 4)


def compute_variance_mart(
    regions: list[RegionLine] = Q4_REGIONS,
    opex_lines: list[OpexLine] = Q4_OPEX,
) -> dict[str, Any]:
    reg_rows: list[dict[str, Any]] = []
    tot_bud_rev = 0.0
    tot_act_rev = 0.0
    tot_vol_var = 0.0
    tot_px_var = 0.0

    for rg in regions:
        bud_rev = rg.bud_vol_k * rg.bud_price_m
        act_rev = rg.act_vol_k * rg.act_price_m
        total_var = act_rev - bud_rev
        # Standard exact decomposition:
        # Volume Var = (Act_Vol - Bud_Vol) * Bud_Price
        # Price/Mix Var = (Act_Price - Bud_Price) * Act_Vol
        # Sum = Act_Vol*Act_Price - Bud_Vol*Bud_Price == Total Var (exact!)
        vol_var = (rg.act_vol_k - rg.bud_vol_k) * rg.bud_price_m
        px_var = (rg.act_price_m - rg.bud_price_m) * rg.act_vol_k
        var_pct = (total_var / bud_rev) * 100.0 if bud_rev else 0.0
        decomp_diff = abs((vol_var + px_var) - total_var)
        is_anomaly = abs(var_pct) >= ANOMALY_PCT_THRESHOLD or abs(total_var) >= ANOMALY_ABS_THRESHOLD

        reg_rows.append({
            "region": rg.region,
            "bud_vol_k": rg.bud_vol_k,
            "act_vol_k": rg.act_vol_k,
            "bud_price_m": rg.bud_price_m,
            "act_price_m": rg.act_price_m,
            "bud_rev_b": r3(bud_rev),
            "act_rev_b": r3(act_rev),
            "var_abs_b": r3(total_var),
            "var_pct": round(var_pct, 2),
            "vol_var_b": r3(vol_var),
            "price_var_b": r3(px_var),
            "decomp_diff": round(decomp_diff, 8),
            "favorable": total_var >= 0,
            "anomaly": is_anomaly,
            "status_flag": "ANOMALY" if is_anomaly else "IN_BAND",
        })
        tot_bud_rev += bud_rev
        tot_act_rev += act_rev
        tot_vol_var += vol_var
        tot_px_var += px_var

    opex_rows: list[dict[str, Any]] = []
    tot_bud_opex = 0.0
    tot_act_opex = 0.0
    for ox in opex_lines:
        # For expense lines: Actual > Budget is unfavorable (positive overspend)
        var_abs = ox.actual_b - ox.budget_b
        var_pct = (var_abs / ox.budget_b) * 100.0 if ox.budget_b else 0.0
        is_anomaly = abs(var_pct) >= ANOMALY_PCT_THRESHOLD or abs(var_abs) >= ANOMALY_ABS_THRESHOLD
        opex_rows.append({
            "account": ox.account,
            "budget_b": r3(ox.budget_b),
            "actual_b": r3(ox.actual_b),
            "var_abs_b": r3(var_abs),
            "var_pct": round(var_pct, 2),
            "favorable": var_abs <= 0,
            "anomaly": is_anomaly,
            "status_flag": "ANOMALY" if is_anomaly else "IN_BAND",
            "driver_note": ox.driver_note,
        })
        tot_bud_opex += ox.budget_b
        tot_act_opex += ox.actual_b

    rev_var_total = tot_act_rev - tot_bud_rev
    opex_var_total = tot_act_opex - tot_bud_opex
    sum_reg_var = sum(r["var_abs_b"] for r in reg_rows)
    sum_reg_decomp = sum(abs(r["decomp_diff"]) for r in reg_rows)
    recon_diff = abs(sum_reg_var - rev_var_total)
    pv_diff = abs((tot_vol_var + tot_px_var) - rev_var_total)

    # Simple synthetic contribution proxy (30% gross margin less opex)
    bud_ebitda_proxy = tot_bud_rev * 0.30 - tot_bud_opex
    act_ebitda_proxy = tot_act_rev * 0.30 - tot_act_opex

    return {
        "company": "PT Nusantara Sejahtera Fiktif Tbk (NSFT)",
        "period": "Q4 2026 (Synthetic Flash Close)",
        "currency": "IDR Billions",
        "disclaimer": "100% synthetic demonstration dataset for clean-room FP&A portfolio showcase.",
        "thresholds": {
            "anomaly_pct": ANOMALY_PCT_THRESHOLD,
            "anomaly_abs_b": ANOMALY_ABS_THRESHOLD,
        },
        "consolidated": {
            "bud_rev_b": r3(tot_bud_rev),
            "act_rev_b": r3(tot_act_rev),
            "rev_var_b": r3(rev_var_total),
            "rev_var_pct": round((rev_var_total / tot_bud_rev) * 100.0, 2) if tot_bud_rev else 0.0,
            "total_vol_var_b": r3(tot_vol_var),
            "total_price_var_b": r3(tot_px_var),
            "bud_opex_b": r3(tot_bud_opex),
            "act_opex_b": r3(tot_act_opex),
            "opex_var_b": r3(opex_var_total),
            "opex_var_pct": round((opex_var_total / tot_bud_opex) * 100.0, 2) if tot_bud_opex else 0.0,
            "bud_ebitda_proxy_b": r3(bud_ebitda_proxy),
            "act_ebitda_proxy_b": r3(act_ebitda_proxy),
            "ebitda_proxy_var_b": r3(act_ebitda_proxy - bud_ebitda_proxy),
            "anomaly_count": sum(1 for r in reg_rows if r["anomaly"]) + sum(1 for o in opex_rows if o["anomaly"]),
        },
        "regional_revenue": reg_rows,
        "opex_variance": opex_rows,
        "audit": {
            "region_recon_diff": round(recon_diff, 6),
            "price_volume_decomp_diff": round(pv_diff + sum_reg_decomp, 6),
            "status": "PASS" if (recon_diff < 0.01 and pv_diff < 0.01 and sum_reg_decomp < 0.01) else "FAIL",
        },
    }
