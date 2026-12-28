"""Command-line interface for the ESR toolkit."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from . import core


def _print_json(value) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def command_check_e1(_args) -> int:
    metrics = core.e1_metrics()
    print(f"E1 aggregate check: {metrics['status']}")
    print(f"Implementations: {metrics['implementations']}; category rows: {metrics['category_rows']}")
    for arm in ("g1", "g2", "g3"):
        item = metrics["validity"][arm]
        lo, hi = item["ci95"]
        print(f"{arm.upper()}: {item['valid']}/{item['assessed']} ({item['rate_percent']:.1f}%), 95% CI [{lo:.1f}, {hi:.1f}]")
    diff = metrics["g3_minus_g2"]
    lo, hi = diff["ci95_absolute"]
    print(f"G3-G2: {diff['valid_records']:+d} ({diff['relative_to_g2_percent']:+.1f}% relative to G2 valid), 95% CI [{lo}, {hi}]")
    print(f"Validation rejected: {metrics['totals']['validation_rejected']}; backtracked: {metrics['totals']['backtracked']}")
    return 0


def command_plot_rq1(_args) -> int:
    script = core.artifact_root() / "scripts" / "plot_e1_rates.py"
    completed = subprocess.run([sys.executable, str(script)], check=False)
    return completed.returncode


def command_validate(args) -> int:
    result = core.validate_citations(args.records_json_path, args.repo_root, include_rows=bool(args.csv))
    if args.csv:
        import csv
        with open(args.csv, "w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=["group", "record_id", "verdict", "reason", "structural_verdict", "snippet_match"],
            )
            writer.writeheader()
            writer.writerows(result.get("rows", []))
    summary = {key: value for key, value in result.items() if key not in {"rows"}}
    _print_json(summary)
    if args.strict:
        return 0 if result["status"] == "PASS" else 1
    return 0 if result["structural_status"] == "PASS" else 1


def command_check_gate(args) -> int:
    result = core.check_g3_stage_gate(args.analysis_dir)
    _print_json(result)
    return 0 if result["status"] == "PASS" else 1


def command_summarize_ir(args) -> int:
    result = core.summarize_ir_contract(args.ir_json_path)
    _print_json(result)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="esr-cli", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("check-e1", help="validate E1 tables and print frozen metrics + bootstrap CIs")
    p.set_defaults(func=command_check_e1)

    p = sub.add_parser("plot-rq1", help="rebuild the three RQ1/E1 figure panels")
    p.set_defaults(func=command_plot_rq1)

    p = sub.add_parser("validate", help="validate citation provenance in a records JSON or G3 analysis directory")
    p.add_argument("records_json_path")
    p.add_argument("repo_root")
    p.add_argument("--csv", help="write a per-record CSV report")
    p.add_argument("--strict", action="store_true", help="require exact snippet matches as well as structural provenance")
    p.set_defaults(func=command_validate)

    p = sub.add_parser("check-gate", help="check G3 stage files, schema keys, and the backtracking gate")
    p.add_argument("analysis_dir")
    p.set_defaults(func=command_check_gate)

    p = sub.add_parser("summarize-ir", help="summarize a 13_tamarin_ir_contract.json file")
    p.add_argument("ir_json_path")
    p.set_defaults(func=command_summarize_ir)

    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
