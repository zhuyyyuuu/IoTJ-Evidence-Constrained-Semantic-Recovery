# ESR toolkit and MCP server

The repository includes the deterministic Evidence-Constrained Semantic Recovery (ESR) toolkit and its Model Context Protocol (MCP) server. The package is in `src/esr_mcp/`.

## What it provides

The toolkit has no LLM calls and needs no API key. It exposes:

- `scan_protocol_repo`: deterministic protocol-handler file discovery;
- `validate_citations`: file, line, symbol, call-site, and snippet provenance checks;
- `check_g3_stage_gate`: G3 stage-file, schema-key, and Stage 11.5 backtracking checks;
- `summarize_ir_contract`: compact IR / rule-contract summaries;
- `reproduce_e1_metrics`: frozen E1 aggregate checks and implementation-level bootstrap intervals;
- `verify_tamarin_theory`: representative Tamarin theory execution when Tamarin is installed.

The server also exposes G1, G2, and G3 stage prompts and the implementation manifest, schema, and sample IR resources.

## Install

The package targets Python 3.10 or newer.

```bash
python -m pip install -e .
```

This installs the `esr-mcp` server and `esr-cli` command-line interface. The dependencies are listed in `requirements.txt` and `pyproject.toml`.

## Use the CLI

```bash
esr-cli check-e1
esr-cli check-gate examples/flashmq_sample
esr-cli summarize-ir examples/flashmq_sample/13_tamarin_ir_contract.json
esr-cli validate path/to/g3_analysis repo-root
```

The CLI also supports `plot-rq1`, which rebuilds the public E1 figure.

## Start the MCP server

```bash
esr-mcp
```

The server uses stdio transport. A client configuration can invoke the installed module:

```json
{
  "mcpServers": {
    "esr": {
      "command": "python",
      "args": ["-m", "esr_mcp.server"]
    }
  }
}
```

Set `ESR_ARTIFACT_ROOT` when the client starts the server from a different working directory. The default is the repository containing `src/esr_mcp/`.

## Stage gate

`examples/flashmq_sample` contains the public FlashMQ stage sample. It is useful for checking prompt, schema, and CLI behavior without collecting new source data:

```bash
esr-cli check-gate examples/flashmq_sample
```

The expected status is `PASS`. The sample is a sanitized analysis artifact, not a raw execution log.

## Tamarin

`verify_tamarin_theory` accepts the theory stems under `tamarin/`, for example:

```bash
tamarin-prover --prove tamarin/mqtt/F04_Aedes_ClientID.spthy
```

The repository README maps F1–F11 to their theory files and key lemmas. The MCP wrapper returns its expected lemma map whether or not a local Tamarin executable is available.
