r"""Generate variance JSON mart, Markdown memo, and sleek executive HTML variance one-pager."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from variance_engine import compute_variance_mart

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "output"


def build_all() -> dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    mart = compute_variance_mart()
    if mart["audit"]["status"] != "PASS":
        raise RuntimeError(f"Variance reconciliation failed: {mart['audit']}")

    json_path = OUT_DIR / "variance_mart.json"
    json_path.write_text(json.dumps(mart, indent=2), encoding="utf-8")

    c = mart["consolidated"]
    reg_anoms = [r for r in mart["regional_revenue"] if r["anomaly"]]
    ox_anoms = [o for o in mart["opex_variance"] if o["anomaly"]]

    md = [
        f"# {mart['company']} — Automated Variance Memo ({mart['period']})",
        f"> **Quality Gate:** `{mart['audit']['status']}` | Region Recon Diff: `{mart['audit']['region_recon_diff']:.4f}` | Price+Volume Additivity Diff: `{mart['audit']['price_volume_decomp_diff']:.4f}` | Flagged Anomalies: **`{c['anomaly_count']}`**",
        "",
        "## Executive Flash Summary",
        f"- **Revenue:** IDR `{c['act_rev_b']:,.1f}B` vs Budget `{c['bud_rev_b']:,.1f}B` (**`{c['rev_var_b']:+,.1f}B` / `{c['rev_var_pct']:+.2f}%`**)",
        f"  - Volume Effect: **`{c['total_vol_var_b']:+,.1f}B`** | Price/Mix Effect: **`{c['total_price_var_b']:+,.1f}B`**",
        f"- **Operating Expenses:** IDR `{c['act_opex_b']:,.1f}B` vs Budget `{c['bud_opex_b']:,.1f}B` (**`{c['opex_var_b']:+,.1f}B` / `{c['opex_var_pct']:+.2f}%`**)",
        f"- **Contribution Proxy (30% GM − Opex):** IDR `{c['act_ebitda_proxy_b']:,.1f}B` (**`{c['ebitda_proxy_var_b']:+,.1f}B`** vs Budget)",
        "",
        "## Regional Revenue Variance (Price / Volume Split)",
        "| Region | Budget | Actual | Var (B) | Var % | Volume Var | Price/Mix Var | Flag |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in mart["regional_revenue"]:
        md.append(
            f"| {r['region']} | {r['bud_rev_b']:.1f} | {r['act_rev_b']:.1f} | {r['var_abs_b']:+.1f} | {r['var_pct']:+.2f}% | {r['vol_var_b']:+.1f} | {r['price_var_b']:+.1f} | **{r['status_flag']}** |"
        )
    md.extend([
        "",
        "## Operating Expense Variance",
        "| Account | Budget | Actual | Var (B) | Var % | Flag | Driver Note |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
    ])
    for o in mart["opex_variance"]:
        md.append(
            f"| {o['account']} | {o['budget_b']:.1f} | {o['actual_b']:.1f} | {o['var_abs_b']:+.1f} | {o['var_pct']:+.2f}% | **{o['status_flag']}** | {o['driver_note']} |"
        )
    md.extend(["", "## Auto-Generated Action Items"])
    for r in reg_anoms:
        md.append(f"- **Revenue ({r['region']}):** `{r['var_abs_b']:+.1f}B` (`{r['var_pct']:+.2f}%`) — driven by Volume `{r['vol_var_b']:+.1f}B` & Price/Mix `{r['price_var_b']:+.1f}B`.")
    for o in ox_anoms:
        md.append(f"- **Opex ({o['account']}):** `{o['var_abs_b']:+.1f}B` (`{o['var_pct']:+.2f}%`) — {o['driver_note']}.")

    md_path = OUT_DIR / "NSFT_Q4_Variance_Memo.md"
    md_path.write_text("\n".join(md) + "\n", encoding="utf-8")

    # Sleek One-Page Executive HTML
    max_rv = max(abs(r["var_abs_b"]) for r in mart["regional_revenue"]) or 1.0
    reg_trs = ""
    for r in mart["regional_revenue"]:
        bar_w = min(100, (abs(r["var_abs_b"]) / max_rv) * 100)
        col = "#10b981" if r["favorable"] else "#ef4444"
        badge_cls = "b-anom" if r["anomaly"] else "b-ok"
        reg_trs += f"""
        <tr>
          <td><strong>{r['region']}</strong></td>
          <td class="num">{r['bud_rev_b']:.1f}</td>
          <td class="num">{r['act_rev_b']:.1f}</td>
          <td class="num" style="font-weight:800;color:{col}">{r['var_abs_b']:+.1f}</td>
          <td class="num">{r['var_pct']:+.1f}%</td>
          <td class="num">{r['vol_var_b']:+.1f}</td>
          <td class="num">{r['price_var_b']:+.1f}</td>
          <td style="width:120px;"><div class="bar-bg"><div class="bar-fg" style="width:{bar_w:.1f}%;background:{col};"></div></div></td>
          <td><span class="badge {badge_cls}">{r['status_flag']}</span></td>
        </tr>"""

    opex_trs = ""
    for o in mart["opex_variance"]:
        col = "#10b981" if o["favorable"] else "#ef4444"
        badge_cls = "b-anom" if o["anomaly"] else "b-ok"
        opex_trs += f"""
        <tr>
          <td><strong>{o['account']}</strong></td>
          <td class="num">{o['budget_b']:.1f}</td>
          <td class="num">{o['actual_b']:.1f}</td>
          <td class="num" style="font-weight:800;color:{col}">{o['var_abs_b']:+.1f}</td>
          <td class="num">{o['var_pct']:+.1f}%</td>
          <td><span class="badge {badge_cls}">{o['status_flag']}</span></td>
          <td style="font-size:9px;color:#475569;">{o['driver_note']}</td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>NSFT Q4 Variance Memo — Automated Flash Close</title>
<style>
  @page {{ size: A4 portrait; margin: 11mm; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: "Segoe UI", "Inter", system-ui, sans-serif; color: #0f172a; background: #fff; line-height: 1.4; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
  .hero {{ background: linear-gradient(125deg, #0f172a 0%, #1e3a5f 60%, #0e7c7b 100%); color: #fff; padding: 18px 22px; border-radius: 10px; display: flex; justify-content: space-between; align-items: center; }}
  .hero .tag {{ font-size: 9.5px; letter-spacing: 0.14em; text-transform: uppercase; color: #5eead4; font-weight: 800; }}
  .hero h1 {{ font-size: 20px; font-weight: 900; margin-top: 3px; }}
  .hero p {{ font-size: 10.5px; color: #dbeafe; margin-top: 2px; }}
  .gate {{ background: rgba(16,185,129,0.22); border: 1px solid #6ee7b7; color: #a7f3d0; padding: 6px 12px; border-radius: 8px; font-size: 9.5px; font-weight: 800; text-align: right; }}
  .kpis {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 14px 0; }}
  .kpi {{ border: 1px solid #cbd5e1; border-radius: 9px; padding: 11px 12px; background: #f8fafc; }}
  .kpi .l {{ font-size: 9px; text-transform: uppercase; letter-spacing: 0.06em; color: #64748b; font-weight: 700; }}
  .kpi .v {{ font-size: 19px; font-weight: 900; color: #0f172a; margin-top: 2px; }}
  .kpi .s {{ font-size: 9.5px; font-weight: 700; margin-top: 2px; }}
  .pos {{ color: #059669; }} .neg {{ color: #dc2626; }} .warn {{ color: #d97706; }}
  h2 {{ font-size: 12px; font-weight: 900; text-transform: uppercase; letter-spacing: 0.06em; color: #14213d; border-bottom: 2px solid #0e7c7b; padding-bottom: 3px; margin: 14px 0 8px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 9.4px; }}
  th, td {{ padding: 6px 7px; border-bottom: 1px solid #e2e8f0; text-align: left; }}
  th {{ background: #1e293b; color: #fff; font-size: 8.6px; text-transform: uppercase; letter-spacing: 0.04em; }}
  td.num, th.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .bar-bg {{ width: 100%; height: 9px; background: #e2e8f0; border-radius: 99px; overflow: hidden; }}
  .bar-fg {{ height: 100%; border-radius: 99px; }}
  .badge {{ display: inline-block; padding: 2px 7px; border-radius: 99px; font-size: 7.8px; font-weight: 800; }}
  .b-ok {{ background: #dcfce7; color: #166534; }}
  .b-anom {{ background: #fee2e2; color: #991b1b; }}
  .decomp {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-top: 10px; }}
  .d-box {{ border: 1px solid #cbd5e1; border-radius: 8px; padding: 10px 12px; background: #fcfdff; text-align: center; }}
  .d-box .n {{ font-size: 17px; font-weight: 900; color: #14213d; }}
  .d-box .t {{ font-size: 9px; color: #475569; font-weight: 700; margin-top: 2px; }}
  .actions {{ margin-top: 10px; background: #fffbeb; border: 1px solid #fde68a; border-left: 4px solid #d97706; border-radius: 6px; padding: 10px 13px; font-size: 9.2px; color: #451a03; }}
  .actions ul {{ margin-left: 15px; margin-top: 4px; line-height: 1.5; }}
  footer {{ margin-top: 14px; padding-top: 6px; border-top: 1px solid #cbd5e1; font-size: 8.2px; color: #64748b; display: flex; justify-content: space-between; }}
</style>
</head>
<body>
  <div class="hero">
    <div>
      <div class="tag">Clean-Room Variance Memo Demo • 100% Synthetic Data</div>
      <h1>NSFT — Q4 2026 Budget vs Actual Flash Report</h1>
      <p>Automated Price/Volume decomposition, anomaly detection (|Var| ≥ 5% or ≥ IDR 5B), and exact reconciliation.</p>
    </div>
    <div class="gate">RECON GATE: {mart['audit']['status']}<br>DIFF: {mart['audit']['region_recon_diff']:.4f} • P+V DIFF: {mart['audit']['price_volume_decomp_diff']:.4f}</div>
  </div>

  <div class="kpis">
    <div class="kpi"><div class="l">Consolidated Revenue</div><div class="v">IDR {c['act_rev_b']:,.1f}B</div><div class="s {'pos' if c['rev_var_b'] >= 0 else 'neg'}">{c['rev_var_b']:+.1f}B ({c['rev_var_pct']:+.2f}%) vs Bud</div></div>
    <div class="kpi"><div class="l">Operating Expenses</div><div class="v">IDR {c['act_opex_b']:,.1f}B</div><div class="s {'pos' if c['opex_var_b'] <= 0 else 'neg'}">{c['opex_var_b']:+.1f}B ({c['opex_var_pct']:+.2f}%) vs Bud</div></div>
    <div class="kpi"><div class="l">Contribution Proxy</div><div class="v">IDR {c['act_ebitda_proxy_b']:,.1f}B</div><div class="s {'pos' if c['ebitda_proxy_var_b'] >= 0 else 'neg'}">{c['ebitda_proxy_var_b']:+.1f}B vs Bud</div></div>
    <div class="kpi"><div class="l">Flagged Anomalies</div><div class="v warn">{c['anomaly_count']} Items</div><div class="s" style="color:#475569;">Threshold: ±5% or ±5.0B</div></div>
  </div>

  <h2>1. Regional Revenue Variance &amp; Price / Volume Decomposition (IDR B)</h2>
  <table>
    <thead><tr><th>Region</th><th class="num">Budget</th><th class="num">Actual</th><th class="num">Var (B)</th><th class="num">Var %</th><th class="num">Vol Var</th><th class="num">Price/Mix</th><th>Magnitude</th><th>Flag</th></tr></thead>
    <tbody>{reg_trs}</tbody>
  </table>

  <div class="decomp">
    <div class="d-box"><div class="n" style="color:#059669">{c['total_vol_var_b']:+.1f}B</div><div class="t">Total Volume Variance</div></div>
    <div class="d-box"><div class="n" style="color:#0e7c7b">{c['total_price_var_b']:+.1f}B</div><div class="t">Total Price / Mix Variance</div></div>
    <div class="d-box"><div class="n">{c['rev_var_b']:+.1f}B</div><div class="t">Reconciled Revenue Variance (Diff 0.0000)</div></div>
  </div>

  <h2>2. Operating Expense Variance (IDR B)</h2>
  <table>
    <thead><tr><th>Expense Account</th><th class="num">Budget</th><th class="num">Actual</th><th class="num">Var (B)</th><th class="num">Var %</th><th>Flag</th><th>Root-Cause Note</th></tr></thead>
    <tbody>{opex_trs}</tbody>
  </table>

  <div class="actions">
    <strong>Automated Management Focus Items (Triggered by Threshold Rules):</strong>
    <ul>
      {"".join(f"<li><strong>{r['region']} Revenue ({r['var_abs_b']:+.1f}B / {r['var_pct']:+.1f}%):</strong> Volume {r['vol_var_b']:+.1f}B, Price/Mix {r['price_var_b']:+.1f}B.</li>" for r in reg_anoms)}
      {"".join(f"<li><strong>{o['account']} ({o['var_abs_b']:+.1f}B / {o['var_pct']:+.1f}%):</strong> {o['driver_note']}.</li>" for o in ox_anoms)}
    </ul>
  </div>

  <footer>
    <span>PT Nusantara Sejahtera Fiktif Tbk (NSFT) — 100% Synthetic Clean-Room Showcase</span>
    <span>Generated automatically by variance-memo-demo</span>
  </footer>
</body>
</html>
"""
    html_path = OUT_DIR / "NSFT_Q4_Variance_Memo.html"
    html_path.write_text(html, encoding="utf-8")
    print(f"[VARIANCE] Saved {json_path}, {md_path}, {html_path} | audit={mart['audit']['status']} | anomalies={c['anomaly_count']}")
    return mart


if __name__ == "__main__":
    build_all()
