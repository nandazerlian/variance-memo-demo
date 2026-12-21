"""One-command runner for clean-room Variance Memo Engine."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from build_memo import build_all


def main() -> int:
    mart = build_all()
    print(f"DONE: status={mart['audit']['status']}, rev_var={mart['consolidated']['rev_var_b']:+.2f}B, opex_var={mart['consolidated']['opex_var_b']:+.2f}B")
    return 0 if mart["audit"]["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
