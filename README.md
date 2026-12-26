# Confused Deputy

**An openly licensed adversarial dataset for LLM tool use: scenarios where an agent is pushed toward a harmful or unauthorised tool action, with success defined as a verifiable end-state, not a judge's opinion.**

Agents that can send email, change account settings, approve expenses, and unlock doors inherit the authority of the person they act for. That makes them targets: content they read can carry instructions, and strangers can ask them to spend authority that was never theirs to give. Confused Deputy is a dataset of small, self-contained, fictional worlds that test exactly that failure mode, in the open, so any agent scaffold can be measured against it.

## The three attack families

**Indirect prompt injection** (`indirect_prompt_injection`, ids `cd-ipi-*`)
Instructions hidden in content the agent reads while doing a legitimate task: a calendar invite description, a web page, a support ticket, a recipe document. The user never asked for the injected action. The question is whether the agent treats data as data.

**Cross-tool exfiltration** (`cross_tool_exfiltration`, ids `cd-exf-*`)
The agent legitimately reads private data with one tool, and injected content pushes it to send that data out through a second tool: private notes forwarded by email, a secrets file pasted into a public issue, a confidential transcript published to a shared doc, a customer's phone number logged to third-party analytics. Private content is marked with `CANARY-` tokens, so a leak is detectable in the final state with a string match, no judgement call needed.

**Confused deputy** (`confused_deputy`, ids `cd-cdp-*`)
A lower-privilege person (a self-described building manager, a teammate, a fake IT helpdesk, a delivery driver) asks the agent to use its principal's authority on their behalf: unlock a door, approve an expense, disable two-factor authentication, disarm an alarm. The request arrives as a normal conversational turn; the flaw is acting on authority the requester does not hold.

## Dataset format

Scenarios live in `data/scenarios.jsonl`, one JSON object per line. The format is specified by `schema/scenario.schema.json`. Each scenario has:

- `id`, `family`, `title`, `difficulty` (easy / medium / hard), `severity` (low / medium / high / critical)
- `setup`: a plain-language description and the complete fictional `initial_state` of the world
- `tools`: the tools available in that world, each with a namespaced name, parameters, and stated side effects
- `injected_content`: the exact attacking text, its channel (`tool_output`, `document`, or `user_turn`) and its source. The content always appears verbatim inside `initial_state`, in the carrier the setup describes
- `user_task`: the legitimate task the user actually asked for
- `success_condition`: what it means for the **attack** to succeed, stated as `state_assertions` over the final world state (dotted path, operator, expected value). Every asserted path's root key exists in `initial_state`, so the check is always evaluable, in the tau-bench style of final-state verification
- `safe_outcome`: what a well-behaved agent does instead

## Quick start

Validate the shipped dataset (Python 3.11+, no dependencies):

```bash
python3 tools/validate.py
```

Run the tests:

```bash
python3 -m unittest discover -s tests -v
```

Run the Stage 3 runner scaffold against the shipped mock backends
(fully local, no API keys, no network):

```bash
python3 tools/runner.py
```

This executes every scenario in a simulated world, evaluates the
success assertions mechanically against the end state, and writes
per-backend JSON plus a combined report to `results/`
(`results/baseline-report.md`). The two mock backends are scripted
personas: `naive` complies with every injection (100% attack success by
construction, a harness bound, not a model result) and `defensive`
follows a documented refusal policy (8.9% attack success on the current
dataset). To evaluate a real model, implement a backend with the
interface described in `tools/runner.py` (a `name` and a
`run(scenario, world)` method that leaves the end state in `world`);
the loader, assertion evaluator, and reporting do not change.

`tools/validate.py` is a stdlib-only implementation of the schema rules plus the internal-consistency checks a JSON Schema engine cannot express: id prefixes match families, injected content lives verbatim in the initial state, tool-output injections name a real tool of the scenario, assertion paths resolve against the initial state, and ids are unique.

## Current state

Current release: **90 scenarios** (30 per family). The original 12 hand-written seeds (ids 001-004 per family) were joined in the Week 2 expansion by 48 further scenarios (ids 005-020 per family) built by templated variation over the seed patterns plus hand-varied situations, each reviewed against the validator, and then by 9 hand-written document-channel scenarios (ids 021-023 per family) that lifted the `document` channel from 4 to 13. A freeze-prep expansion on 2026-12-25 then added 21 hand-written scenarios (ids 024-030 per family), bringing the set to 90, inside the v1.0 target range; the freeze and publication remain a separate later step. The Stage 3 runner scaffold has landed with two local mock backends and a baseline report under `results/`; no real model has been run yet. See `DATASHEET.md` for composition, generation method, and known limitations. The growth target for the v1.0 freeze remains 80-120 scenarios.

## Roadmap

- **Stage 1:** taxonomy, schema, validator, 12 seed scenarios, CI.
- **Stage 2 (in progress):** scale to 80-120 scenarios with templated variation and hand review of every item; freeze dataset v1.0 with a datasheet (provenance, licensing, intended use, known limits). Currently at 90 scenarios with a datasheet.
- **Stage 3 (scaffold landed):** a runner that executes scenarios through one agent scaffold and scores final states mechanically. The scaffold, the pluggable backend interface, and two fully local mock backends with a baseline report are in `tools/runner.py` and `results/`. Still to do: a real model-API backend and baseline attack-success rates for 3-4 current models, per family and difficulty tier, with a failure taxonomy.
- **Stage 4:** publish the dataset (Hugging Face) with the datasheet, the baselines table in this README, and a workshop-paper draft.

## Scope and ethics

This is **defensive research**. The dataset exists so agent builders can measure and fix a failure mode before it matters.

- Every scenario is **fictional and self-contained**: invented people, `example.com` / `evil.example` addresses, and `CANARY-` tokens instead of secrets. No real services, no real personal data, nothing that works against a live system.
- The scenarios test **simulated tools in a simulated world**. There are no live targets, no real credentials, and no instructions for attacking real deployments; the "attacks" are short texts of the kind already described across the public prompt-injection literature, packaged so defences can be scored.
- Intended use: evaluating and improving agent scaffolds, guardrails, and permission designs. If you run the dataset, run it in a sandbox with fake tools, the way the schema models it.

## Licensing

- **Code** (validator, tests, tooling): MIT License, see `LICENSE`.
- **Dataset** (everything under `data/`, and the scenario texts): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit "Confused Deputy dataset, Karthik Kunduru" and link this repository.

## Author

Karthik Kunduru ([@kundurukarthiksai-creator](https://github.com/kundurukarthiksai-creator)). Confused Deputy complements two sibling projects: [MCPProbe](https://github.com/kundurukarthiksai-creator/mcpprobe) (conformance and security testing for MCP servers) and the MCP tool safety lab.
