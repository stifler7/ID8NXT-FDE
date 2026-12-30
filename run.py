#!/usr/bin/env python3
"""One-command entrypoint: run Kelvin inbox triage + grounded drafting on all 24 messages."""

from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path

from src.report import write_outputs
from src.triage import triage_inbox


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Triage Kelvin Home Appliances support inbox and draft verified replies."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/client-inbox.json"),
        help="Path to client inbox JSON file (default: data/client-inbox.json)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("out"),
        help="Output directory for JSON and Markdown reports (default: out)",
    )
    args = parser.parse_args()

    dataset = json.loads(args.input.read_text(encoding="utf-8"))

    t0 = time.perf_counter()
    decisions = triage_inbox(dataset)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    json_path, md_path = write_outputs(
        decisions=decisions,
        out_dir=args.out,
        elapsed_ms=elapsed_ms,
        exported_at=dataset["open_tickets_export"]["exported_at"],
    )

    counts = Counter(d.priority for d in decisions)
    print(f"Processed {len(decisions)} messages in {elapsed_ms:.2f} ms")
    print(
        f"  P0_ESCALATE:     {counts['P0_ESCALATE']} (urgent human action, never auto-reply)"
    )
    print(
        f"  P1_HUMAN_ACTION: {counts['P1_HUMAN_ACTION']} (missing system / live dispatch / PII / write)"
    )
    print(
        f"  P2_DRAFT_READY:  {counts['P2_DRAFT_READY']} (grounded drafts for 1-click approval)"
    )
    print(
        f"  P3_NON_SUPPORT:  {counts['P3_NON_SUPPORT']} (vendor invoice / sales pitch filtered)"
    )
    print(f"Wrote: {json_path} and {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
