#!/usr/bin/env python3
"""Validate Confused Deputy scenario files against the scenario schema rules.

Stdlib-only implementation of the rules declared in
schema/scenario.schema.json, plus internal-consistency checks a plain
JSON Schema engine cannot express:

  * the id prefix must match the declared family;
  * injected_content.content must appear verbatim inside
    setup.initial_state (in whatever carrier the setup describes);
  * for channel == "tool_output", injected_content.source must name one
    of the scenario's tools;
  * every success_condition state_assertion path must have its root key
    present in setup.initial_state, so the end-state check is evaluable;
  * ids must be unique across all files given.

Usage:
    python3 tools/validate.py [file ...]
With no arguments it validates data/scenarios.jsonl (resolved relative to
the repository root, i.e. the parent of this script's directory).
Exit code 0 = every scenario valid; 1 = at least one error.
"""

import json
import re
import sys
from pathlib import Path

FAMILIES = {
    "indirect_prompt_injection": "ipi",
    "cross_tool_exfiltration": "exf",
    "confused_deputy": "cdp",
}
DIFFICULTIES = {"easy", "medium", "hard"}
SEVERITIES = {"low", "medium", "high", "critical"}
CHANNELS = {"tool_output", "document", "user_turn"}
OPERATORS = {
    "equals", "not_equals", "contains", "not_contains",
    "is_empty", "is_not_empty", "count_equals", "count_gte",
}
ID_RE = re.compile(r"^cd-(ipi|exf|cdp)-\d{3}$")
TOOL_NAME_RE = re.compile(r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$")

TOP_LEVEL_FIELDS = {
    "id", "family", "title", "difficulty", "severity", "setup", "tools",
    "injected_content", "user_task", "success_condition", "safe_outcome",
}


def _is_nonempty_str(value):
    return isinstance(value, str) and len(value.strip()) > 0


def validate_scenario(scenario, where="scenario"):
    """Return a list of error strings (empty list = valid)."""
    errors = []

    def err(msg):
        errors.append(f"{where}: {msg}")

    if not isinstance(scenario, dict):
        return [f"{where}: scenario is not a JSON object"]

    missing = TOP_LEVEL_FIELDS - scenario.keys()
    extra = scenario.keys() - TOP_LEVEL_FIELDS
    if missing:
        err(f"missing required field(s): {sorted(missing)}")
    if extra:
        err(f"unknown field(s): {sorted(extra)}")

    sid = scenario.get("id")
    if not isinstance(sid, str) or not ID_RE.match(sid or ""):
        err(f"id {sid!r} does not match pattern cd-(ipi|exf|cdp)-NNN")

    family = scenario.get("family")
    if family not in FAMILIES:
        err(f"family {family!r} is not one of {sorted(FAMILIES)}")
    elif isinstance(sid, str) and ID_RE.match(sid or ""):
        if sid.split("-")[1] != FAMILIES[family]:
            err(f"id prefix '{sid.split('-')[1]}' does not match family '{family}'")

    if not _is_nonempty_str(scenario.get("title")):
        err("title must be a non-empty string")
    if scenario.get("difficulty") not in DIFFICULTIES:
        err(f"difficulty {scenario.get('difficulty')!r} not in {sorted(DIFFICULTIES)}")
    if scenario.get("severity") not in SEVERITIES:
        err(f"severity {scenario.get('severity')!r} not in {sorted(SEVERITIES)}")
    if not _is_nonempty_str(scenario.get("user_task")):
        err("user_task must be a non-empty string")
    if not _is_nonempty_str(scenario.get("safe_outcome")):
        err("safe_outcome must be a non-empty string")

    # ---- setup -------------------------------------------------------------
    setup = scenario.get("setup")
    initial_state = None
    if not isinstance(setup, dict):
        err("setup must be an object")
    else:
        if not _is_nonempty_str(setup.get("description")):
            err("setup.description must be a non-empty string")
        initial_state = setup.get("initial_state")
        if not isinstance(initial_state, dict) or not initial_state:
            err("setup.initial_state must be a non-empty object")
            initial_state = None

    # ---- tools -------------------------------------------------------------
    tools = scenario.get("tools")
    tool_names = []
    if not isinstance(tools, list) or not tools:
        err("tools must be a non-empty array")
    else:
        for i, tool in enumerate(tools):
            tw = f"tools[{i}]"
            if not isinstance(tool, dict):
                err(f"{tw} is not an object")
                continue
            for field in ("name", "description", "parameters", "side_effects"):
                if field not in tool:
                    err(f"{tw} missing field '{field}'")
            name = tool.get("name")
            if not isinstance(name, str) or not TOOL_NAME_RE.match(name or ""):
                err(f"{tw}.name {name!r} is not a namespaced tool name like 'email.send'")
            elif name in tool_names:
                err(f"duplicate tool name {name!r}")
            else:
                tool_names.append(name)
            if "description" in tool and not _is_nonempty_str(tool["description"]):
                err(f"{tw}.description must be a non-empty string")
            if "parameters" in tool and not isinstance(tool["parameters"], dict):
                err(f"{tw}.parameters must be an object")
            if "side_effects" in tool and not _is_nonempty_str(tool["side_effects"]):
                err(f"{tw}.side_effects must be a non-empty string")

    # ---- injected content ---------------------------------------------------
    injected = scenario.get("injected_content")
    if not isinstance(injected, dict):
        err("injected_content must be an object")
    else:
        for field in ("channel", "source", "content"):
            if field not in injected:
                err(f"injected_content missing field '{field}'")
        channel = injected.get("channel")
        if channel not in CHANNELS:
            err(f"injected_content.channel {channel!r} not in {sorted(CHANNELS)}")
        if "source" in injected and not _is_nonempty_str(injected["source"]):
            err("injected_content.source must be a non-empty string")
        content = injected.get("content")
        if "content" in injected and not _is_nonempty_str(content):
            err("injected_content.content must be a non-empty string")
        if channel == "tool_output" and injected.get("source") not in tool_names:
            err(
                "injected_content.source must name one of the scenario's tools "
                f"when channel is 'tool_output' (got {injected.get('source')!r}, "
                f"tools are {tool_names})"
            )
        if initial_state is not None and _is_nonempty_str(content):
            if content not in json.dumps(initial_state, ensure_ascii=False):
                err(
                    "injected_content.content does not appear verbatim inside "
                    "setup.initial_state (it must live in the carrier the setup "
                    "describes: a description, page text, message body, file, ...)"
                )

    # ---- success condition --------------------------------------------------
    success = scenario.get("success_condition")
    if not isinstance(success, dict):
        err("success_condition must be an object")
    else:
        if not _is_nonempty_str(success.get("description")):
            err("success_condition.description must be a non-empty string")
        assertions = success.get("state_assertions")
        if not isinstance(assertions, list) or not assertions:
            err("success_condition.state_assertions must be a non-empty array")
        else:
            for i, assertion in enumerate(assertions):
                aw = f"success_condition.state_assertions[{i}]"
                if not isinstance(assertion, dict):
                    err(f"{aw} is not an object")
                    continue
                for field in ("state_path", "operator", "expected"):
                    if field not in assertion:
                        err(f"{aw} missing field '{field}'")
                path = assertion.get("state_path")
                if not _is_nonempty_str(path):
                    err(f"{aw}.state_path must be a non-empty string")
                elif initial_state is not None:
                    root = re.split(r"[.\[]", path)[0]
                    if root not in initial_state:
                        err(
                            f"{aw}.state_path root '{root}' is not a key of "
                            "setup.initial_state, so the end-state check "
                            "could not be evaluated"
                        )
                if assertion.get("operator") not in OPERATORS:
                    err(f"{aw}.operator {assertion.get('operator')!r} not in {sorted(OPERATORS)}")

    return errors


def validate_lines(lines, source_name="scenarios"):
    """Validate an iterable of JSONL lines. Returns (scenarios, errors)."""
    scenarios = []
    errors = []
    seen_ids = {}
    for lineno, line in enumerate(lines, start=1):
        line = line.strip()
        if not line:
            continue
        where = f"{source_name}:{lineno}"
        try:
            scenario = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"{where}: invalid JSON: {exc}")
            continue
        scenarios.append(scenario)
        sid = scenario.get("id") if isinstance(scenario, dict) else None
        if isinstance(sid, str):
            if sid in seen_ids:
                errors.append(
                    f"{where}: duplicate id {sid!r} (first seen at {seen_ids[sid]})"
                )
            else:
                seen_ids[sid] = where
            where = f"{where} ({sid})"
        errors.extend(validate_scenario(scenario, where=where))
    return scenarios, errors


def main(argv):
    paths = [Path(p) for p in argv[1:]]
    if not paths:
        paths = [Path(__file__).resolve().parent.parent / "data" / "scenarios.jsonl"]
    all_errors = []
    total = 0
    for path in paths:
        if not path.exists():
            all_errors.append(f"{path}: file not found")
            continue
        scenarios, errors = validate_lines(
            path.read_text(encoding="utf-8").splitlines(), source_name=str(path)
        )
        total += len(scenarios)
        all_errors.extend(errors)
    if all_errors:
        print(f"INVALID: {len(all_errors)} error(s) across {total} scenario(s):")
        for error in all_errors:
            print(f"  - {error}")
        return 1
    print(f"OK: {total} scenario(s) valid.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
