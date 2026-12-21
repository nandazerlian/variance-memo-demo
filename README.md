# Variance Memo Demo — Automated Budget vs Actual & Price/Volume Engine

![100% Synthetic Clean-Room](https://img.shields.io/badge/data-100%25%20Synthetic%20Clean--Room-0e7c7b) ![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776ab) ![pytest Verified](https://img.shields.io/badge/tests-pytest%20verified-10b981)

A **100% synthetic, clean-room** FP&A automation showcase that turns regional Budget vs Actual numbers into a reconciled one-page executive flash memo in under 1 second.

> **Live Interactive Demo:** [https://begalborsky-ux.github.io/variance-memo-demo/](https://begalborsky-ux.github.io/variance-memo-demo/) (opens `output/NSFT_Q4_Variance_Memo.html` directly in your browser).

> **Disclaimer:** Uses fictional company *PT Nusantara Sejahtera Fiktif Tbk (NSFT)* with synthetic Q4 numbers. Zero real corporate data.

![NSFT Q4 Variance Memo Preview](assets/variance_memo_preview.png)

## What It Automates
- Exact **Price/Mix vs Volume Variance Decomposition** (`Vol + Price == Total Var` to `0.0000`)
- Exact **Regional-to-Consolidated Reconciliation Gate**
- Automated **Anomaly Flagging** (`|Var %| >= 5.0%` or `|Var| >= IDR 5.0B`)
- Outputs `variance_mart.json`, `NSFT_Q4_Variance_Memo.md`, `NSFT_Q4_Variance_Memo.html`, and printable A4 PDF

## Quick Start
```bash
python run_all.py
pytest -v
```
