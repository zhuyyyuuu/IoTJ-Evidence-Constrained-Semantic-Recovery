"""Deterministic core for the ESR evidence-constrained semantic recovery tooling.

This module is intentionally free of LLM calls. It contains:
  - the E1 aggregate loader and cluster-bootstrap metrics;
  - a deterministic protocol-repository scanner;
  - citation validation;
  - G3 stage-gate checking;
  - a compact IR/Model Contract summarizer;
  - a thin wrapper around the local Tamarin executable.

The MCP server and the CLI both call these functions.
"""
from __future__ import annotations

import csv
import json
import os
import random
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path
from typing import Any, Iterable

STAGE_ORDER = [
    "run_config",
    "role_file_discovery",
    "state_inventory",
    "message_event_inventory",
    "condition_slices",
    "state_mutation_slices",
    "receive_driven_single_steps",
    "send_single_steps",
    "internal_event_single_steps",
    "error_abnormal_single_steps",
    "single_step_coupling_closure",
    "completeness_backtracking",
    "candidate_validation",
    "vulnerability_paths_only",
    "tamarin_ir_contract",
    "index",
]

STAGE_ALIASES = {
    "05_state_mutation_slices.json": ["05_state_mutations.json"],
    "06_receive_driven_single_steps.json": ["06_single_steps.json"],
    "index.json": ["14_index.json"],
}

PROTOCOL_KEYWORDS = {
    "MQTT": [
        "mqtt", "connect", "connack", "publish", "puback", "pubrec", "pubrel",
        "pubcomp", "subscribe", "suback", "unsubscribe", "unsuback", "disconnect",
        "auth", "will", "keepalive", "session", "acl", "topic", "broker",
    ],
    "CoAP": [
        "coap", "observe", "block1", "block2", "option", "resource", "request",
        "response", "oscore", "proxy", "session", "confirmable", "ack", "rst",
        "token", "mid",
    ],
    "DDS": [
        "dds", "rtps", "spdp", "sedp", "participant", "reader", "writer",
        "discovery", "guid", "domain", "qos", "liveliness", "handshake",
        "security", "reliable", "datareader", "datawriter",
    ],
}

LANGUAGES = {
    ".c": "C", ".h": "C", ".cc": "C++", ".cpp": "C++", ".hpp": "C++",
    ".java": "Java", ".cs": "C#", ".rs": "Rust", ".go": "Go", ".py": "Python",
    ".erl": "Erlang", ".hrl": "Erlang", ".js": "JavaScript", ".ts": "TypeScript",
    ".jsx": "JavaScript", ".tsx": "TypeScript",
}

SKIP_DIRS = {
    ".git", ".github", ".gitlab", "node_modules", "vendor", "build", "dist",
    "target", "out", "bin", "obj", "__pycache__", ".venv", "venv", "man",
}

TAMARIN_EXPECTED = {
    "F01_FastDDS_PreAuthAllocation": {
        "protocol": "DDS", "falsified": ["failed_auth_removes_entry"],
        "verified": ["exists_residual_entry", "exists_authenticated_entry"],
    },
    "F02_Comqtt_Will_ACL": {
        "protocol": "MQTT", "falsified": ["will_publish_authorized"],
        "verified": ["exists_normal_trace", "exists_will_trace", "exists_alias_trace"],
    },
    "F02_VerneMQ_Will_ACL": {
        "protocol": "MQTT", "falsified": ["will_publish_authorized"],
        "verified": ["exists_normal_trace", "exists_will_trace", "exists_will_connect_check", "exists_will_reg_authorized"],
    },
    "F03_Aiocoap_Proxy": {
        "protocol": "CoAP", "falsified": ["proxy_requires_auth"],
        "verified": ["proxy_auth_exists", "proxy_exists", "ssrf_exists", "authorized_forward_exists"],
    },
    "F03_Libcoap_Proxy": {
        "protocol": "CoAP", "falsified": ["observe_requires_auth", "proxy_requires_auth"],
        "verified": ["observe_exists", "proxy_exists", "ssrf_exists"],
    },
    "F04_Aedes_ClientID": {
        "protocol": "MQTT", "falsified": ["id_knowledge_not_session_control", "auto_id_not_predictable"],
        "verified": ["exists_connect_and_publish", "exists_will_lifecycle", "exists_clean_will_cancel"],
    },
    "F05_Gmqtt_SessionExpiry": {
        "protocol": "MQTT", "falsified": ["expiry_bounded"],
        "verified": ["exists_over_limit_session_present", "exists_connect_clamped"],
    },
    "F05_Emqx_SessionExpiry": {
        "protocol": "MQTT", "falsified": ["expiry_bounded"],
        "verified": ["exists_over_limit_session_present", "exists_connect_clamped"],
    },
    "F06_Moquette_SecondConnect": {
        "protocol": "MQTT", "falsified": ["second_connect_no_will"],
        "verified": ["exists_attack", "exists_normal_will_delivery"],
    },
    "F07_MQTTnet_RPC": {
        "protocol": "MQTT", "falsified": ["response_from_server"],
        "verified": ["exists_attack", "exists_normal_trace"],
    },
    "F08_NanoMQ_SubscribeDeny": {
        "protocol": "MQTT", "falsified": ["denied_subscribe_disconnects"],
        "verified": ["exists_denied_subscribe", "exists_normal_subscribe"],
    },
    "F09_FlashMQ_QoS2PID": {
        "protocol": "MQTT", "falsified": ["denied_qos2_releases_pid"],
        "verified": ["exists_denied_qos2", "exists_pid_reuse"],
    },
    "F10_Comqtt_TopicAlias": {
        "protocol": "MQTT", "falsified": ["alias_register_needs_acl", "alias_register_authorized"],
        "verified": ["exists_normal_trace", "exists_will_trace", "exists_alias_trace"],
    },
    "F11_CycloneDDS_GUIDLocator": {
        "protocol": "DDS", "falsified": ["locator_update_effective"],
        "verified": ["exists_update_ignored", "exists_secure_update", "exists_normal_resolution"],
    },
}


# ---------------------------------------------------------------------------
# Artifact paths and loaders
# ---------------------------------------------------------------------------

def artifact_root() -> Path:
    """Resolve the public artifact root.

    EDITED: an environment variable can override the checkout location for MCP
    client configurations. The default is the repository containing this file.
    """
    candidates: list[Path] = []
    env = os.environ.get("ESR_ARTIFACT_ROOT")
    if env:
        candidates.append(Path(env))
    here = Path(__file__).resolve()
    if len(here.parents) >= 3:
        candidates.append(here.parents[2])
    candidates.append(Path.cwd())
    for candidate in candidates:
        if (candidate / "data" / "E1_28.csv").is_file() and (candidate / "prompts_and_schemas" / "G3_stage_schemas.json").is_file():
            return candidate.resolve()
    raise RuntimeError("Cannot locate the ESR artifact root; set ESR_ARTIFACT_ROOT.")


def _load_csv(name: str) -> list[dict[str, str]]:
    with (artifact_root() / "data" / name).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _load_csv_path(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _load_json(path: Path) -> Any:
    with path.open(encoding="utf-8-sig") as handle:
        return json.load(handle)


def load_manifest_bridge() -> list[dict[str, str]]:
    """Adapt the public seven-column manifest to the core's field names."""
    manifest = _load_csv_path(artifact_root() / "manifest" / "implementations_28.csv")
    upstream = {r["Implementation"]: r["Repository"] for r in _load_csv_path(artifact_root() / "manifest" / "upstream_repositories.csv")}
    e1 = {r["implementation"]: r for r in _load_csv("E1_28.csv")}
    aliases = {"Mochi": "mochi", "HiveMQ CE": "hivemq", "NanoMQ": "nanomq", "Californium": "californium", "Leshan": "leshan", "golioth-zephyr": "golioth"}
    rows = []
    for row in manifest:
        name = row["Implementation"]
        key = aliases.get(name, name)
        rows.append({
            "impl_key": key,
            "implementation": name,
            "protocol": row["Protocol"],
            "repo_url": upstream.get(name, ""),
            "commit": row["Git Revision"],
            "revision_kind": e1.get(key, {}).get("revision_kind", ""),
            "language": row["Language"],
            "type": row["Type"],
            "loc": row["LOC"],
            "official": "",
            "repository": upstream.get(name, ""),
        })
    return rows


def load_implementations() -> list[dict[str, str]]:
    return load_manifest_bridge()


def load_e1_28() -> list[dict[str, str]]:
    return _load_csv("E1_28.csv")


def load_e1_112() -> list[dict[str, str]]:
    return _load_csv("E1_112.csv")


def load_validation_counts() -> dict[str, int]:
    return _load_json(artifact_root() / "data" / "e1_validation_counts.json")


def load_stage_schemas() -> dict[str, Any]:
    return _load_json(artifact_root() / "prompts_and_schemas" / "G3_stage_schemas.json")


def load_stage_schema_templates() -> dict[str, dict[str, Any]]:
    return load_stage_schemas()["stages"]


# ---------------------------------------------------------------------------
# E1 metrics
# ---------------------------------------------------------------------------

def _bootstrap_ci(rows: list[dict[str, str]], metric, reps: int = 2000, seed: int = 42) -> list[float]:
    rng = random.Random(seed)
    k = len(rows)
    values = []
    for _ in range(reps):
        sample = [rows[rng.randrange(k)] for _ in range(k)]
        values.append(metric(sample))
    values.sort()
    return [values[int(0.025 * reps)], values[int(0.975 * reps) - 1]]


def _rate(sample: list[dict[str, str]], valid_key: str, assessed_key: str) -> float:
    valid = sum(int(row[valid_key]) for row in sample)
    assessed = sum(int(row[assessed_key]) for row in sample)
    return 100.0 * valid / assessed


def _g3_minus_g2(sample: list[dict[str, str]]) -> int:
    return sum(int(row["g3_valid"]) - int(row["g2_valid"]) for row in sample)


def _rate_ci(rows, valid_key, assessed_key, reps, seed):
    return _bootstrap_ci(rows, lambda sample: _rate(sample, valid_key, assessed_key), reps, seed)


def e1_metrics(reps: int = 2000, seed: int = 42) -> dict[str, Any]:
    """Validate the released E1 tables and recompute frozen metrics plus bootstrap CIs."""
    rows = load_e1_28()
    rows112 = load_e1_112()
    impls = load_implementations()
    counts = load_validation_counts()

    if len(rows) != 28:
        raise ValueError(f"E1_28.csv: expected 28 implementations, found {len(rows)}")
    if len(rows112) != 112:
        raise ValueError(f"E1_112.csv: expected 112 category rows, found {len(rows112)}")
    if len(impls) != 28:
        raise ValueError(f"implementations_28.csv: expected 28 rows, found {len(impls)}")

    keys28 = [r["implementation"] for r in rows]
    keys112 = {r["implementation"] for r in rows112}
    keys_impl = {r["impl_key"] for r in impls}
    if len(set(keys28)) != 28:
        raise ValueError("Duplicate implementation keys in E1_28.csv")
    if set(keys28) != keys112 or set(keys28) != keys_impl:
        raise ValueError("Implementation keys do not match across the three tables")

    by_impl: dict[str, dict[str, int]] = {}
    for row in rows112:
        key = row["implementation"]
        acc = by_impl.setdefault(key, {name: 0 for name in ("g1_raw_valid", "g1_raw_assessed", "g2_valid", "g2_assessed", "g3_valid", "g3_assessed", "g3_main_file_records", "g3_verdict_total_minus_main_file")})
        for name in acc:
            acc[name] += int(row[name])

    categories = Counter("msgevt" if str(r["category"]).lower() in {"message/event", "msgevt"} else str(r["category"]).lower() for r in rows112)
    if dict(categories) != {"state": 28, "msgevt": 28, "guard": 28, "effect": 28}:
        raise ValueError(f"Unexpected E1_112 category counts: {dict(categories)}")

    for row in rows:
        key = row["implementation"]
        sums = by_impl[key]
        g1_valid = int(row["g1_valid"])
        g1_assessed = int(row["g1_assessed"])
        excluded = int(row["g1_excluded_protocol_irrelevant"])
        if g1_valid + excluded != sums["g1_raw_valid"]:
            raise ValueError(f"G1 valid mismatch for {key}")
        if g1_assessed + excluded != sums["g1_raw_assessed"]:
            raise ValueError(f"G1 denominator mismatch for {key}")
        if int(row["g2_valid"]) != sums["g2_valid"] or int(row["g2_assessed"]) != sums["g2_assessed"]:
            raise ValueError(f"G2 mismatch for {key}")
        if int(row["g3_valid"]) != sums["g3_valid"] or int(row["g3_assessed"]) != sums["g3_assessed"]:
            raise ValueError(f"G3 mismatch for {key}")
        if int(row["g3_main_file_records"]) != sums["g3_main_file_records"] or int(row["g3_verdict_total_minus_main_file"]) != sums["g3_verdict_total_minus_main_file"]:
            raise ValueError(f"G3 main-file mismatch for {key}")

    manifest_by_key = {row["impl_key"]: row for row in impls}
    for row in rows:
        man = manifest_by_key[row["implementation"]]
        if man["protocol"] != row["protocol"]:
            raise ValueError(f"Protocol mismatch for {row['implementation']}")
        if man["commit"] != row["revision"] or man["revision_kind"] != row["revision_kind"]:
            raise ValueError(f"Revision mismatch for {row['implementation']}")

    totals = {
        "g1_valid": sum(int(r["g1_valid"]) for r in rows),
        "g1_assessed": sum(int(r["g1_assessed"]) for r in rows),
        "g1_excluded_protocol_irrelevant": sum(int(r["g1_excluded_protocol_irrelevant"]) for r in rows),
        "g1_valid_untagged": sum(int(r["g1_valid_untagged"]) for r in rows),
        "g2_valid": sum(int(r["g2_valid"]) for r in rows),
        "g2_assessed": sum(int(r["g2_assessed"]) for r in rows),
        "g3_valid": sum(int(r["g3_valid"]) for r in rows),
        "g3_assessed": sum(int(r["g3_assessed"]) for r in rows),
        "g3_minus_g2_valid": sum(int(r["g3_minus_g2_valid"]) for r in rows),
        "g3_main_file_records": sum(int(r["g3_main_file_records"]) for r in rows),
        "g3_verdict_total_minus_main_file": sum(int(r["g3_verdict_total_minus_main_file"]) for r in rows),
    }
    expected_totals = {
        "g1_valid": 3555, "g1_assessed": 3658,
        "g2_valid": 3665, "g2_assessed": 3764,
        "g3_valid": 4779, "g3_assessed": 4840,
        "g3_minus_g2_valid": 1114,
        "g3_main_file_records": 4784,
        "g3_verdict_total_minus_main_file": 56,
    }
    for name, expected in expected_totals.items():
        if totals[name] != expected:
            raise ValueError(f"Frozen total mismatch for {name}: {totals[name]} != {expected}")
    if totals["g1_excluded_protocol_irrelevant"] != 236 or totals["g1_valid_untagged"] != 147:
        raise ValueError("G1 filter totals do not match the frozen values")
    if counts.get("g1_valid") != totals["g1_valid"] or counts.get("g2_valid") != totals["g2_valid"] or counts.get("g3_valid") != totals["g3_valid"]:
        raise ValueError("e1_validation_counts.json does not match the tables")
    if counts.get("validation_rejected") != 194 or counts.get("backtracked") != 433:
        raise ValueError("Unexpected validation/backtracking counts")

    protocols = ["MQTT", "CoAP", "DDS"]
    validity = {}
    for arm, valid_key, assessed_key in (("g1", "g1_valid", "g1_assessed"), ("g2", "g2_valid", "g2_assessed"), ("g3", "g3_valid", "g3_assessed")):
        estimate = _rate(rows, valid_key, assessed_key)
        validity[arm] = {
            "valid": totals[valid_key],
            "assessed": totals[assessed_key],
            "rate_percent": round(estimate, 4),
            "ci95": [round(x, 4) for x in _rate_ci(rows, valid_key, assessed_key, reps, seed)],
        }
    diff_ci = _bootstrap_ci(rows, _g3_minus_g2, reps, seed)
    relative = 100.0 * totals["g3_minus_g2_valid"] / totals["g2_valid"]
    by_protocol = {}
    for protocol in protocols:
        subset = [r for r in rows if r["protocol"] == protocol]
        by_protocol[protocol] = {
            arm: {
                "rate_percent": round(_rate(subset, valid_key, assessed_key), 4),
                "ci95": [round(x, 4) for x in _rate_ci(subset, valid_key, assessed_key, reps, seed)],
            }
            for arm, valid_key, assessed_key in (("g1", "g1_valid", "g1_assessed"), ("g2", "g2_valid", "g2_assessed"), ("g3", "g3_valid", "g3_assessed"))
        }

    return {
        "status": "PASS",
        "implementations": 28,
        "category_rows": 112,
        "bootstrap": {"reps": reps, "seed": seed, "unit": "implementation", "interval": "95% percentile"},
        "totals": {**totals, "validation_rejected": counts["validation_rejected"], "backtracked": counts["backtracked"]},
        "validity": validity,
        "g3_minus_g2": {
            "valid_records": totals["g3_minus_g2_valid"],
            "relative_to_g2_percent": round(relative, 4),
            "ci95_absolute": [int(round(x)) for x in diff_ci],
        },
        "by_protocol": by_protocol,
    }


# ---------------------------------------------------------------------------
# Scanner
# ---------------------------------------------------------------------------

def _file_category(relative: Path) -> str:
    parts = [part.lower() for part in relative.parts]
    if any(part in {"test", "tests", "testing", "fuzz", "fuzztests"} for part in parts):
        return "test"
    if any(part in {"example", "examples", "demo", "demos", "sample", "samples"} for part in parts):
        return "example"
    if relative.suffix.lower() in {".h", ".hpp", ".hrl"}:
        return "header"
    return "source"


def scan_protocol_repo(repo_root: str, protocol: str = "MQTT", max_results: int = 200) -> dict[str, Any]:
    """Deterministic Scanner: identify candidate protocol-processing files."""
    protocol = protocol.upper()
    if protocol not in PROTOCOL_KEYWORDS:
        raise ValueError(f"Unsupported protocol: {protocol}")
    root = Path(repo_root).resolve()
    if not root.is_dir():
        raise ValueError(f"Not a directory: {repo_root}")
    keywords = PROTOCOL_KEYWORDS[protocol]
    category_weight = {"source": 1.0, "header": 0.8, "test": 0.5, "example": 0.3}
    candidates = []
    scanned = 0
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in LANGUAGES:
            continue
        relative = path.relative_to(root)
        if any(part in SKIP_DIRS for part in relative.parts):
            continue
        scanned += 1
        try:
            content = path.read_text(encoding="utf-8", errors="replace")[:1_000_000].lower()
        except OSError:
            continue
        filename = path.name.lower()
        filename_hits = [kw for kw in keywords if kw in filename]
        content_hits = [kw for kw in keywords if kw in content]
        if not filename_hits and len(content_hits) < 2:
            continue
        score = (3.0 * len(filename_hits) + min(len(content_hits), 50)) * category_weight[_file_category(relative)]
        if score < 2.0:
            continue
        candidates.append({
            "path": relative.as_posix(),
            "language": LANGUAGES.get(path.suffix.lower(), "unknown"),
            "category": _file_category(relative),
            "score": round(score, 2),
            "filename_matches": filename_hits,
            "content_matches": content_hits,
            "bytes": path.stat().st_size,
        })
    candidates.sort(key=lambda item: (-item["score"], item["path"]))
    return {
        "protocol": protocol,
        "repo_root": str(root),
        "files_scanned": scanned,
        "candidate_count": len(candidates),
        "candidates": candidates[:max_results],
        "truncated": len(candidates) > max_results,
    }


# ---------------------------------------------------------------------------
# Citation validation
# ---------------------------------------------------------------------------

def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def _read_source_lines(repo: str, rel_path: str):
    path = Path(repo) / rel_path.replace("\\", "/")
    if not path.is_file():
        base = Path(rel_path).name
        found = None
        for root, _, files in os.walk(repo):
            if base in files:
                found = Path(root) / base
                break
        path = found
    if path is None or not path.is_file():
        return None, None
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines(), path
    except OSError:
        return None, None


def _function_candidates(function_name: str) -> list[str]:
    if not function_name:
        return []
    names: list[str] = []
    for part in re.split(r"\s*/\s*|,\s*", function_name):
        part = re.sub(r"^(class|struct|enum|interface)\s+", "", part.strip(), flags=re.I)
        part = part.split("(", 1)[0].strip()
        for token in re.split(r"\s+and\s+", part):
            token = token.strip().strip("&*")
            if "::" in token:
                token = token.split("::")[-1]
            if "." in token:
                token = token.split(".")[-1]
            token = token.strip()
            if token and token not in names:
                names.append(token)
    return names


def _check_structural(repo: str, evidence: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    file_name = evidence.get("file") or evidence.get("defined_in") or ""
    function_name = evidence.get("function") or ""
    line_start = evidence.get("line_start")
    line_end = evidence.get("line_end")
    if not file_name:
        return "no_evidence", {}
    lines, full_path = _read_source_lines(repo, file_name)
    if lines is None:
        return "citation_invalid", {"reason": "file_not_found", "file": file_name}
    total = len(lines)
    detail = {"file": os.path.relpath(full_path, repo) if full_path else file_name, "n_lines": total}
    if isinstance(line_start, int) and isinstance(line_end, int):
        if not (1 <= line_start <= total and 1 <= line_end <= total and line_start <= line_end):
            return "citation_invalid", {**detail, "reason": "lines_out_of_range"}
        detail["claimed"] = f"{line_start}-{line_end}"
    if function_name:
        if isinstance(line_start, int):
            window = "\n".join(lines[max(0, line_start - 11):(line_end or total) + 11])
        else:
            window = "\n".join(lines)
        whole = "\n".join(lines)
        candidates = _function_candidates(function_name)
        if candidates and not any(name in window or name in whole for name in candidates):
            return "citation_invalid", {**detail, "reason": "function_not_found", "function": function_name}
    return "structural_valid", detail


def _check_snippet(lines: list[str], evidence: dict[str, Any]) -> tuple[bool, str]:
    snippet = evidence.get("snippet") or ""
    line_start = evidence.get("line_start")
    line_end = evidence.get("line_end")
    total = len(lines)
    if not snippet:
        return True, "no_snippet"
    target = _norm(snippet)
    if len(target) < 25:
        lo = max(0, (line_start or 1) - 4)
        hi = min(total, (line_end or total) + 4)
        window_lines = [_norm(line) for line in lines[lo:hi]]
        if any(target == item or target in item for item in window_lines):
            return True, ""
        if any(target == _norm(line) or target in _norm(line) for line in lines):
            return True, "located_other_line"
        return False, "snippet_mismatch"
    fragment = target[:120]
    haystack = _norm("\n".join(lines))
    if fragment and fragment not in haystack:
        fragment = target[:60]
        if fragment not in haystack:
            return False, "snippet_mismatch"
    return True, ""


def _check_evidence(repo: str, evidence: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    structural, detail = _check_structural(repo, evidence)
    if structural != "structural_valid":
        return structural, detail
    lines, _ = _read_source_lines(repo, evidence.get("file") or evidence.get("defined_in") or "")
    ok, reason = _check_snippet(lines or [], evidence)
    if not ok:
        return "citation_invalid", {**detail, "reason": reason}
    return "fully_valid", detail


def _record_id(record: dict[str, Any]) -> str:
    for key in ("state_id", "cs_id", "condition_id", "sm_id", "mutation_id", "step_id", "single_step_id"):
        if record.get(key):
            return str(record[key])
    return "?"


def _find_stage_file(analysis_dir: Path, filename: str) -> Path | None:
    for name in [filename] + STAGE_ALIASES.get(filename, []):
        path = analysis_dir / name
        if path.is_file():
            return path
    return None


def merge_g3_records(analysis_dir: str) -> dict[str, list[dict[str, Any]]]:
    """Build the four-group view from an analysis_output directory.

    The view is used only for citation checking; it is not a replacement for
    the stage JSON files.
    """
    directory = Path(analysis_dir)
    if not directory.is_dir():
        raise ValueError(f"Not a directory: {analysis_dir}")
    merged: dict[str, list[dict[str, Any]]] = {
        "states": [],
        "condition_slices": [],
        "state_mutations": [],
        "single_steps": [],
    }
    state_file = _find_stage_file(directory, "02_state_inventory.json")
    if state_file:
        merged["states"] = _load_json(state_file).get("states") or []
    condition_file = _find_stage_file(directory, "04_condition_slices.json")
    if condition_file:
        data = _load_json(condition_file)
        merged["condition_slices"] = data.get("condition_slices") or data.get("conditions") or data.get("slices") or []
    mutation_file = _find_stage_file(directory, "05_state_mutation_slices.json")
    if mutation_file:
        data = _load_json(mutation_file)
        merged["state_mutations"] = data.get("state_mutations") or data.get("mutations") or data.get("mutation_slices") or []
    for name in ("06_receive_driven_single_steps.json", "07_send_single_steps.json", "08_internal_event_single_steps.json", "09_error_abnormal_single_steps.json"):
        path = _find_stage_file(directory, name)
        if path:
            data = _load_json(path)
            merged["single_steps"].extend(data.get("single_steps") or data.get("steps") or [])
    if not any(merged.values()):
        raise ValueError(f"No citation-bearing stage files found in {analysis_dir}")
    return merged


def validate_citations(records_json_path: str, repo_root: str, include_rows: bool = False) -> dict[str, Any]:
    """Check provenance at two layers: structural coordinates and exact snippet content."""
    path = Path(records_json_path)
    if path.is_dir():
        payload = merge_g3_records(str(path))
    else:
        payload = _load_json(path)
    rows = []
    groups = {}
    for group in ("states", "condition_slices", "state_mutations", "single_steps"):
        records = payload.get(group, [])
        stats = {
            "total": len(records), "fully_valid": 0, "citation_invalid": 0, "no_evidence": 0, "reasons": {},
            "structural": {"valid": 0, "invalid": 0, "no_evidence": 0},
            "snippet": {"checked": 0, "exact": 0, "mismatch": 0, "not_checked": 0},
        }
        for record in records:
            evidence_items = record.get("evidence") or []
            if isinstance(evidence_items, dict):
                evidence_items = [evidence_items]
            rid = _record_id(record)
            if not evidence_items and record.get("defined_in") and (record.get("line_start") or record.get("line_end")):
                evidence_items = [{
                    "file": record.get("defined_in"),
                    "function": record.get("function_name") or "",
                    "line_start": record.get("line_start"),
                    "line_end": record.get("line_end"),
                    "snippet": "",
                }]
            if not evidence_items:
                stats["no_evidence"] += 1
                stats["structural"]["no_evidence"] += 1
                stats["snippet"]["not_checked"] += 1
                rows.append({"group": group, "record_id": rid, "verdict": "no_evidence", "reason": "", "structural_verdict": "no_evidence", "snippet_match": None})
                continue
            structural_ok = True
            snippet_ok = True
            snippet_checked = False
            reason = ""
            for evidence in evidence_items:
                structural, detail = _check_structural(repo_root, evidence)
                if structural != "structural_valid":
                    structural_ok = False
                    reason = detail.get("reason", "")
                    break
                lines, _ = _read_source_lines(repo_root, evidence.get("file") or evidence.get("defined_in") or "")
                good, snippet_reason = _check_snippet(lines or [], evidence)
                if snippet_reason != "no_snippet":
                    snippet_checked = True
                if not good:
                    snippet_ok = False
                    reason = snippet_reason
                    break
            structural_verdict = "structural_valid" if structural_ok else ("no_evidence" if not evidence_items else "citation_invalid")
            if not structural_ok:
                stats["structural"]["invalid"] += 1
                combined = "citation_invalid"
            else:
                stats["structural"]["valid"] += 1
                combined = "fully_valid" if snippet_ok else "citation_invalid"
            if snippet_checked:
                stats["snippet"]["checked"] += 1
                stats["snippet"]["exact" if snippet_ok else "mismatch"] += 1
            else:
                stats["snippet"]["not_checked"] += 1
            if combined == "fully_valid":
                stats["fully_valid"] += 1
            else:
                stats["citation_invalid"] += 1
            if reason:
                stats["reasons"][reason] = stats["reasons"].get(reason, 0) + 1
            rows.append({
                "group": group,
                "record_id": rid,
                "verdict": combined,
                "reason": reason,
                "structural_verdict": structural_verdict,
                "snippet_match": None if not snippet_checked else snippet_ok,
            })
        groups[group] = stats

    total = sum(s["total"] for s in groups.values())
    valid = sum(s["fully_valid"] for s in groups.values())
    invalid = sum(s["citation_invalid"] for s in groups.values())
    no_evidence = sum(s["no_evidence"] for s in groups.values())
    structural_valid = sum(s["structural"]["valid"] for s in groups.values())
    structural_invalid = sum(s["structural"]["invalid"] for s in groups.values())
    structural_no_evidence = sum(s["structural"]["no_evidence"] for s in groups.values())
    snippet_checked = sum(s["snippet"]["checked"] for s in groups.values())
    snippet_exact = sum(s["snippet"]["exact"] for s in groups.values())
    snippet_mismatch = sum(s["snippet"]["mismatch"] for s in groups.values())
    snippet_not_checked = sum(s["snippet"]["not_checked"] for s in groups.values())
    result = {
        "status": "PASS" if invalid == 0 and no_evidence == 0 else "WARN",
        "structural_status": "PASS" if structural_invalid == 0 and structural_no_evidence == 0 else "WARN",
        "groups": groups,
        "totals": {
            "total": total,
            "fully_valid": valid,
            "citation_invalid": invalid,
            "no_evidence": no_evidence,
            "valid_rate_percent": round(100.0 * valid / total, 2) if total else 0.0,
            "structural_valid": structural_valid,
            "structural_invalid": structural_invalid,
            "structural_no_evidence": structural_no_evidence,
            "structural_valid_rate_percent": round(100.0 * structural_valid / total, 2) if total else 0.0,
            "snippet_checked": snippet_checked,
            "snippet_exact": snippet_exact,
            "snippet_mismatch": snippet_mismatch,
            "snippet_not_checked": snippet_not_checked,
            "snippet_exact_rate_percent": round(100.0 * snippet_exact / snippet_checked, 2) if snippet_checked else 0.0,
        },
        "failures": [row for row in rows if row["verdict"] != "fully_valid"],
        "structural_failures": [row for row in rows if row["structural_verdict"] != "structural_valid"],
    }
    if include_rows:
        result["rows"] = rows
    return result


# ---------------------------------------------------------------------------
# G3 stage gate
# ---------------------------------------------------------------------------

def _as_bool(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        if value.strip().lower() == "true":
            return True
        if value.strip().lower() == "false":
            return False
    return None


def check_g3_stage_gate(analysis_dir: str) -> dict[str, Any]:
    """Check stage completeness, schema keys, and the Stage 11.5 backtracking gate."""
    directory = Path(analysis_dir)
    if not directory.is_dir():
        raise ValueError(f"Not a directory: {analysis_dir}")
    meta = load_stage_schemas()
    templates = meta["stages"]
    output_files = meta["output_files"]
    stage_results = []
    all_present = True
    all_schema_ok = True
    for stage in STAGE_ORDER:
        expected = output_files.get(stage)
        template = templates.get(stage, {})
        if not expected:
            stage_results.append({"stage": stage, "present": False, "schema_ok": False, "errors": ["No output filename in schema map"]})
            all_present = False
            all_schema_ok = False
            continue
        path = _find_stage_file(directory, expected)
        item = {
            "stage": stage,
            "expected_file": expected,
            "actual_file": path.name if path else None,
            "present": path is not None,
            "schema_ok": False,
            "missing_keys": [],
            "stage_field": None,
            "ready_for_next_stage": None,
            "ready_for_vulnerability_extraction": None,
            "errors": [],
        }
        if path is None:
            all_present = False
            item["errors"].append("missing_stage_file")
            stage_results.append(item)
            continue
        try:
            data = _load_json(path)
        except Exception as exc:  # noqa: BLE001 - report the parse error to the caller
            item["errors"].append(f"json_parse_error: {exc}")
            all_schema_ok = False
            stage_results.append(item)
            continue
        if not isinstance(data, dict):
            item["errors"].append("top_level_not_object")
            all_schema_ok = False
            stage_results.append(item)
            continue
        required = set(template.keys())
        missing = sorted(required - set(data.keys()))
        item["missing_keys"] = missing
        item["schema_ok"] = not missing
        if missing:
            all_schema_ok = False
        item["stage_field"] = data.get("stage")
        if item["stage_field"] != stage:
            item["errors"].append("stage_field_mismatch")
        if "ready_for_next_stage" in data:
            item["ready_for_next_stage"] = _as_bool(data.get("ready_for_next_stage"))
        if "ready_for_vulnerability_extraction" in data:
            item["ready_for_vulnerability_extraction"] = _as_bool(data.get("ready_for_vulnerability_extraction"))
        stage_results.append(item)

    by_stage = {item["stage"]: item for item in stage_results}
    stage11 = by_stage.get("completeness_backtracking", {}).get("ready_for_vulnerability_extraction")
    stage11_5 = by_stage.get("candidate_validation", {}).get("ready_for_vulnerability_extraction")
    ready_for_12 = bool(stage11 is True and stage11_5 is True)
    next_stage_flags = [item["ready_for_next_stage"] for item in stage_results if item["ready_for_next_stage"] is not None]
    all_ready_for_next = all(next_stage_flags)
    status = "PASS" if all_present and all_schema_ok and ready_for_12 and all_ready_for_next else ("BLOCKED" if all_present and all_schema_ok else "INCOMPLETE")
    return {
        "status": status,
        "ok": status == "PASS",
        "analysis_dir": str(directory),
        "all_stage_files_present": all_present,
        "all_schemas_valid": all_schema_ok,
        "all_stages_ready_for_next": all_ready_for_next,
        "ready_for_vulnerability_extraction": ready_for_12,
        "stage11_ready": stage11,
        "stage11_5_ready": stage11_5,
        "stages": stage_results,
    }


# ---------------------------------------------------------------------------
# IR summary
# ---------------------------------------------------------------------------

def _stage_list_count(analysis_dir: Path, expected: str, keys: Iterable[str]) -> int | None:
    path = _find_stage_file(analysis_dir, expected)
    if path is None:
        return None
    data = _load_json(path)
    for key in keys:
        if isinstance(data.get(key), list):
            return len(data[key])
    return 0


def summarize_ir_contract(ir_json_path: str) -> dict[str, Any]:
    """Summarize a 13_tamarin_ir_contract.json and, when present, sibling stage JSONs."""
    path = Path(ir_json_path)
    data = _load_json(path)
    parent = path.parent
    stage_counts = {
        "state_variables": _stage_list_count(parent, "02_state_inventory.json", ("state_variables",)),
        "states": _stage_list_count(parent, "02_state_inventory.json", ("states",)),
        "messages_or_events": _stage_list_count(parent, "03_message_event_inventory.json", ("messages_or_events", "messages")),
        "conditions": _stage_list_count(parent, "04_condition_slices.json", ("conditions", "condition_slices", "slices")),
        "mutations": _stage_list_count(parent, "05_state_mutation_slices.json", ("mutations", "state_mutations", "mutation_slices")),
        "transitions": None,
    }
    if stage_counts["transitions"] is None:
        total = 0
        found = False
        for name in ("06_receive_driven_single_steps.json", "07_send_single_steps.json", "08_internal_event_single_steps.json", "09_error_abnormal_single_steps.json"):
            count = _stage_list_count(parent, name, ("single_steps", "steps"))
            if count is not None:
                found = True
                total += count
        stage_counts["transitions"] = total if found else None
    stage_counts = {key: value for key, value in stage_counts.items() if value is not None}
    stages_available = bool(stage_counts)

    facts = data.get("fact_candidates") or []
    action_events = data.get("action_event_candidates") or []
    contracts = data.get("rule_contracts") or []
    lemmas = data.get("lemma_intents") or []
    facts_by_kind = Counter(str(item.get("fact_kind", "unknown")) for item in facts)
    event_by_kind = Counter(str(item.get("event_kind", "unknown")) for item in action_events)
    contracts_by_kind = Counter(str(item.get("rule_kind", "unknown")) for item in contracts)
    lemmas_by_kind = Counter(str(item.get("property_kind", "unknown")) for item in lemmas)
    requires_conditions = sum(len(item.get("requires_conditions") or []) for item in contracts)
    ordering_constraints = sum(len(item.get("ordering_constraints") or []) for item in contracts)
    effect_signals = sum(
        len(item.get(field_name) or [])
        for item in contracts
        for field_name in ("pre_auth_effects", "pre_acl_effects", "pre_owner_check_effects", "post_failure_residual_facts")
    )
    transition_refs = sum(len(item.get("source_single_step_refs") or []) for item in contracts)
    state_like_kinds = {"state", "session", "role", "auth", "acl", "owner", "identity", "key", "subscription", "retained", "will", "queue", "inflight", "timer", "persistent", "linear"}
    state_like_facts = sum(count for kind, count in facts_by_kind.items() if kind in state_like_kinds)

    summary = {
        "states": stage_counts.get("states", state_like_facts),
        "state_variables": stage_counts.get("state_variables"),
        "messages": stage_counts.get("messages_or_events", len(action_events)),
        "guards": stage_counts.get("conditions", requires_conditions),
        "effects": stage_counts.get("mutations", effect_signals),
        "transitions": stage_counts.get("transitions", transition_refs),
        "rule_contracts": len(contracts),
        "lemma_intents": len(lemmas),
        "facts_total": len(facts),
        "action_events_total": len(action_events),
    }
    return {
        "stage": data.get("stage", "tamarin_ir_contract"),
        "do_not_generate_spthy": data.get("do_not_generate_spthy"),
        "summary": summary,
        "stage_counts_available": stages_available,
        "stage_counts": stage_counts,
        "ir_counts": {
            "facts_total": len(facts),
            "facts_by_kind": dict(facts_by_kind),
            "action_events_total": len(action_events),
            "action_events_by_kind": dict(event_by_kind),
            "rule_contracts_total": len(contracts),
            "rule_contracts_by_kind": dict(contracts_by_kind),
            "guards_requires_conditions": requires_conditions,
            "ordering_constraints": ordering_constraints,
            "effect_signals": effect_signals,
            "transition_single_step_refs": transition_refs,
            "lemma_intents_total": len(lemmas),
            "lemma_intents_by_property_kind": dict(lemmas_by_kind),
        },
        "unresolved_modeling_questions": len(data.get("unresolved_modeling_questions") or []),
        "source_mapping_records": len(data.get("source_mapping") or []),
        "unresolved_items": len(data.get("unresolved_items") or []),
    }


# ---------------------------------------------------------------------------
# Tamarin
# ---------------------------------------------------------------------------

def verify_tamarin_theory(model_name: str) -> dict[str, Any]:
    """Run a representative Tamarin theory when Tamarin is available."""
    name = Path(model_name).name
    if name.endswith(".spthy"):
        name = name[:-6]
    if name not in TAMARIN_EXPECTED:
        raise ValueError(f"Unknown representative model: {model_name}")
    model_path = next((artifact_root() / "tamarin").rglob(f"{name}.spthy"), None)
    if model_path is None or not model_path.is_file():
        raise FileNotFoundError(name)
    expected = TAMARIN_EXPECTED[name]
    tamarin = shutil.which("tamarin-prover")
    result: dict[str, Any] = {
        "model": name,
        "path": model_path.relative_to(artifact_root()).as_posix(),
        "available": tamarin is not None,
        "expected": expected,
    }
    if tamarin is None:
        result["prerequisites"] = "tamarin-prover and Maude (including prelude.maude) are required to execute the proof."
        return result
    try:
        completed = subprocess.run([tamarin, "--prove", str(model_path)], capture_output=True, text=True, timeout=600)
    except subprocess.TimeoutExpired:
        result["error"] = "tamarin-prover timed out after 600 seconds"
        return result
    output = completed.stdout + "\n" + completed.stderr
    lemma_lines = re.findall(r"^(\S+) \((?:all-traces|exists-trace)\): (falsified|verified)", output, re.M)
    result.update({
        "returncode": completed.returncode,
        "falsified": [lemma for lemma, verdict in lemma_lines if verdict == "falsified"],
        "verified": [lemma for lemma, verdict in lemma_lines if verdict == "verified"],
        "parse_errors": sum(1 for line in output.splitlines() if "user error" in line.lower() or "parse error" in line.lower()),
    })
    if completed.returncode != 0:
        result["stderr_tail"] = completed.stderr[-1200:]
    return result


# ---------------------------------------------------------------------------
# Prompt/resource helpers
# ---------------------------------------------------------------------------

def _read_prompt(name: str) -> str:
    return (artifact_root() / "prompts_and_schemas" / name).read_text(encoding="utf-8")


def g1_prompt(impl: str, protocol: str) -> str:
    return _read_prompt("G1_direct_prompt.txt").replace("{impl}", impl).replace("{protocol}", protocol)


def g2_prompt(impl: str, protocol: str) -> str:
    return _read_prompt("G2_schema_prompt.txt").replace("{impl}", impl).replace("{protocol}", protocol)


def _normalize_stage_id(stage_id: str) -> str:
    value = str(stage_id).strip().lower().replace("stage", "").strip().replace("_", ".")
    if value in {"0", "00"}:
        return "00"
    if value in {"1", "01"}:
        return "01"
    if value in {"2", "02"}:
        return "02"
    if value in {"3", "03"}:
        return "03"
    if value in {"4", "04"}:
        return "04"
    if value in {"5", "05"}:
        return "05"
    if value in {"6", "06"}:
        return "06"
    if value in {"7", "07"}:
        return "07"
    if value in {"8", "08"}:
        return "08"
    if value in {"9", "09"}:
        return "09"
    if value in {"10"}:
        return "10"
    if value in {"11"}:
        return "11"
    if value in {"11.5", "11.5."}:
        return "11.5"
    if value in {"12"}:
        return "12"
    if value in {"13"}:
        return "13"
    if value in {"14"}:
        return "14"
    raise ValueError(f"Unknown G3 stage id: {stage_id}")


def g3_stage_prompt(stage_id: str) -> str:
    """Return the global G3 rules plus the requested stage section."""
    stage = _normalize_stage_id(stage_id)
    text = _read_prompt("G3_ours_prompt.md")
    lines = text.splitlines()
    stage00 = next((i for i, line in enumerate(lines) if re.match(r"^Stage 00\b", line)), None)
    if stage00 is None:
        raise ValueError("G3 prompt does not contain a Stage 00 header")
    stage_patterns = {
        "00": r"^Stage 00\b", "01": r"^Stage 01\b", "02": r"^Stage 02\b", "03": r"^Stage 03\b",
        "04": r"^Stage 04\b", "05": r"^Stage 05\b", "06": r"^Stage 06\b", "07": r"^Stage 07\b",
        "08": r"^Stage 08\b", "09": r"^Stage 09\b", "10": r"^Stage 10\b", "11": r"^Stage 11(?!\.)",
        "11.5": r"^Stage 11\.5", "12": r"^Stage 12\b", "13": r"^Stage 13\b", "14": r"^Stage 14\b",
    }
    pattern = stage_patterns.get(stage)
    if pattern is None:
        raise ValueError(f"Unknown G3 stage id: {stage_id}")
    start = next((i for i, line in enumerate(lines) if re.match(pattern, line)), None)
    if start is None:
        raise ValueError(f"Stage {stage} not found in the G3 prompt")
    next_stage = next(
        (i for i in range(start + 1, len(lines)) if re.match(r"^Stage\s+([0-9]+(?:\.[0-9]+)?)", lines[i]) and not re.match(pattern, lines[i])),
        len(lines),
    )
    global_rules = "\n".join(lines[:stage00]).rstrip()
    stage_section = "\n".join(lines[start:next_stage]).rstrip()
    return f"{global_rules}\n\n### Requested stage: {stage}\n\n{stage_section}\n"


def schema_resource(schema_name: str) -> str:
    mapping = {
        "g2": "semantic_record.schema.json",
        "g2_schema": "semantic_record.schema.json",
        "g3": "G3_stage_schemas.json",
        "g3_stage": "G3_stage_schemas.json",
        "shared_evidence": "shared_evidence.schema.json",
        "evidence": "shared_evidence.schema.json",
    }
    filename = mapping.get(schema_name.lower())
    if filename is None:
        raise ValueError(f"Unknown schema resource: {schema_name}")
    return _read_prompt(filename)


def manifest_resource() -> str:
    return json.dumps(load_implementations(), ensure_ascii=False, indent=2)


def sample_ir_resource() -> str:
    return (artifact_root() / "examples" / "flashmq_sample" / "13_tamarin_ir_contract.json").read_text(encoding="utf-8")
