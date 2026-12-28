from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from esr_mcp import core  # noqa: E402


def test_e1_metrics() -> None:
    metrics = core.e1_metrics(reps=100)
    assert metrics["status"] == "PASS"
    assert metrics["implementations"] == 28
    assert metrics["category_rows"] == 112
    assert metrics["totals"]["g1_valid"] == 3555
    assert metrics["totals"]["g2_valid"] == 3665
    assert metrics["totals"]["g3_valid"] == 4779
    assert metrics["totals"]["g3_main_file_records"] == 4784


def test_manifest_alignment() -> None:
    implementations = core.load_implementations()
    e1 = core.load_e1_28()
    assert len(implementations) == len(e1) == 28
    assert {row["impl_key"] for row in implementations} == {row["implementation"] for row in e1}
    assert all(row["repo_url"].startswith("https://github.com/") for row in implementations)


def test_prompt_and_schema_resources() -> None:
    assert "gmqtt" in core.g1_prompt("gmqtt", "MQTT")
    assert "gmqtt" in core.g2_prompt("gmqtt", "MQTT")
    assert core.g3_stage_prompt("00")
    assert core.g3_stage_prompt("11.5")
    assert core.schema_resource("g2")
    assert core.schema_resource("g3")
    assert core.schema_resource("shared_evidence")


def test_stage_gate_sample() -> None:
    result = core.check_g3_stage_gate(str(ROOT / "examples" / "flashmq_sample"))
    assert result["status"] == "PASS"
    assert result["ready_for_vulnerability_extraction"] is True


def test_sample_ir_resource() -> None:
    assert "rule_contracts" in core.sample_ir_resource()
