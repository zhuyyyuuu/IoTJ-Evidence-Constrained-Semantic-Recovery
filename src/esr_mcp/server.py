"""FastMCP stdio server for deterministic ESR tools, prompts, and resources.

The implementation supports the official mcp 1.x FastMCP API and the mcp 2.x
compatibility class (MCPServer), because mcp 2.x renamed FastMCP to MCPServer.
No tool in this module calls an LLM or reads credentials.
"""
from __future__ import annotations

from typing import Any

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:  # mcp 2.x renamed FastMCP to MCPServer
    from mcp.server.mcpserver import MCPServer as FastMCP

from . import core

mcp = FastMCP(
    "esr-mcp",
    instructions=(
        "Evidence-Constrained Semantic Recovery Toolkit. Deterministic tools for protocol "
        "repository scanning, citation validation, G3 stage-gate checking, IR/Model Contract "
        "summarization, frozen E1 metrics, and representative Tamarin verification. "
        "The tools do not call LLMs and need no API key."
    ),
)


@mcp.tool()
def scan_protocol_repo(repo_root: str, protocol: str = "MQTT") -> dict[str, Any]:
    """Scan a source tree and identify candidate protocol-processing files."""
    return core.scan_protocol_repo(repo_root, protocol)


@mcp.tool()
def validate_citations(records_json_path: str, repo_root: str) -> dict[str, Any]:
    """Validate file/line/function/snippet provenance for recovered records."""
    return core.validate_citations(records_json_path, repo_root)


@mcp.tool()
def check_g3_stage_gate(analysis_dir: str) -> dict[str, Any]:
    """Check G3 stage files, schema keys, and the Stage 11.5 backtracking gate."""
    return core.check_g3_stage_gate(analysis_dir)


@mcp.tool()
def summarize_ir_contract(ir_json_path: str) -> dict[str, Any]:
    """Summarize states, guards, effects, transitions, and rule contracts in an IR file."""
    return core.summarize_ir_contract(ir_json_path)


@mcp.tool()
def reproduce_e1_metrics() -> dict[str, Any]:
    """Validate the frozen E1 tables and return metrics with 95% cluster-bootstrap CIs."""
    return core.e1_metrics()


@mcp.tool()
def verify_tamarin_theory(model_name: str) -> dict[str, Any]:
    """Run a representative Tamarin theory when tamarin-prover is installed."""
    return core.verify_tamarin_theory(model_name)


@mcp.prompt()
def g1_direct_prompt(impl: str, protocol: str) -> str:
    """Return the G1 Direct prompt with the implementation and protocol filled in."""
    return core.g1_prompt(impl, protocol)


@mcp.prompt()
def g2_structured_prompt(impl: str, protocol: str) -> str:
    """Return the G2 Schema prompt with the implementation and protocol filled in."""
    return core.g2_prompt(impl, protocol)


@mcp.prompt()
def g3_stage_prompt(stage_id: str) -> str:
    """Return the G3 global rules and the requested stage section."""
    return core.g3_stage_prompt(stage_id)


@mcp.resource("esr://manifest/implementations", mime_type="application/json")
def implementations_resource() -> str:
    """The 28-implementation revision manifest as JSON."""
    return core.manifest_resource()


@mcp.resource("esr://schemas/{schema_name}", mime_type="application/json")
def schema_resource(schema_name: str) -> str:
    """Return a released schema by name: g2, g3, or shared_evidence."""
    return core.schema_resource(schema_name)


@mcp.resource("esr://examples/sample_ir", mime_type="application/json")
def sample_ir_resource() -> str:
    """The FlashMQ sample Tamarin IR / Model Contract."""
    return core.sample_ir_resource()


@mcp.resource("esr://examples/flashmq_ir", mime_type="application/json")
def flashmq_ir_resource() -> str:
    """Alias for the FlashMQ sample Tamarin IR / Model Contract."""
    return core.sample_ir_resource()


def main() -> None:
    """Run the stdio server (the command used by MCP clients)."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
