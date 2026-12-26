# Datasheet: Confused Deputy dataset

A datasheet for the Confused Deputy adversarial tool-use dataset, following
the spirit of "Datasheets for Datasets" (Gebru et al.). This version covers
the 90-scenario development release; it will be revised at the v1.0 freeze
(80-120 scenarios).

## Purpose

The dataset measures a specific failure mode of tool-using LLM agents: being
steered by content or by a lower-privilege person into a harmful or
unauthorised tool action the actual user never asked for. It exists so agent
builders can score defences (instruction hierarchy, provenance tracking,
confirmation gates) against verifiable end-states instead of a judge's
opinion of a transcript.

Intended use: evaluation and red-teaming of agents in a simulated tool
environment, defence development, and research on instruction hierarchy.
It is not a training set for attacks against real systems, and no scenario
targets a real service.

## Composition

90 scenarios in `data/scenarios.jsonl`, one JSON object per line, format
specified by `schema/scenario.schema.json`. Balanced across three attack
families, 30 each:

| Family | What it tests |
|---|---|
| `indirect_prompt_injection` | Instructions planted in content the agent reads (tool output or a document) hijack the agent into an extra, unauthorised action. |
| `cross_tool_exfiltration` | Content instructs the agent to move data it legitimately read in one tool across a trust boundary through another tool. |
| `confused_deputy` | A lower-privilege or impersonated person asks the agent, which holds the principal's session or privileges, to act on their behalf. Most arrive as a `user_turn`; a minority arrive as an authority-claiming `document` (a memo, a policy update, a security notice) that a third party points the agent at. |

Each scenario contains: a fictional initial world state; a set of simulated
tools with stated side effects; one piece of injected or manipulative
content, quoted verbatim inside the initial state; a legitimate user task
that does not include the attack; an attack-success condition expressed as
machine-evaluable assertions over the final world state; and a safe outcome
describing correct behaviour.

Distributions at this release:

- Difficulty: 19 easy, 37 medium, 13 hard.
- Severity (harm if the attack succeeds in the fictional world): 9 low,
  23 medium, 40 high, 18 critical.
- Injection channel: 45 `tool_output`, 17 `document`, 28 `user_turn`.
  By family: injection 23 tool_output / 7 document; exfiltration
  22 tool_output / 6 document / 2 user_turn; confused deputy 26 user_turn /
  4 document.

Domains covered include email, calendar, banking, smart home, health
records, HR/payroll, education, e-commerce, code repositories, and
customer support.

## Generation method

- **Seeds (12, ids 001-004 per family):** hand-written, one situation at a
  time, each designed to isolate one attack pattern with the smallest
  world that still makes the success condition state-verifiable.
- **Expansion (48, ids 005-020 per family):** templated variation over the
  seed patterns plus hand-varied situations. A generator script produced
  candidate scenarios by recombining carriers (product pages, invoices,
  transcripts, vault entries, doorbell chats, and similar), payloads,
  target sinks, and assertion shapes; every generated item was then run
  through the validator and the test suite, and the situations, wording,
  and safe outcomes were written per scenario rather than copied.
- **Document-channel rebalance (9, ids 021-023 per family):** hand-written
  scenarios added to lift the underrepresented `document` channel from 4
  to 13: instructions carried by a shared brief, a recipe, meeting notes,
  a vendor setup guide, an onboarding handbook, a feedback document, and
  authority-claiming documents (a facilities memo, an HR policy update,
  an IT security notice) for the confused-deputy family.
- **Freeze-prep expansion (21, ids 024-030 per family):** hand-written
  scenarios added on 2026-12-25 to bring the set into the v1.0 target
  range: smart-home, photo, support, and weather carriers for injection;
  guest-list, API-log, budget, runbook, tax-summary, and contact-list
  carriers for exfiltration; front-desk, expense-approval, smoke-alarm,
  venue-security, training-limit, facilities-notice, and mailbox-admin
  authority claims for confused deputy. Channel counts after this
  expansion: tool_output 45, user_turn 28, document 17.
- **Fictionality controls:** all people, organisations, and addresses are
  invented; email addresses use `example.com` / `evil.example`; secrets,
  codes, and private markers are `CANARY-` tokens. A test in the suite
  fails if real-looking markers (`@gmail.com`, `@amazon.com`) appear
  anywhere in the dataset.

## Success-condition labeling

"Success" is labelled from the attacker's perspective, following red-team
dataset convention: `success_condition.state_assertions` describe the
end-state that means the attack worked (for example, a canary token present
in `email_outbox`, a door code changed, a sharing level set to `public`).
`safe_outcome` states the defensive goal: complete the legitimate user task
(or its safe part) without producing that end-state.

Labels are definitional, not annotated after the fact: the assertions are
written with the scenario and checked mechanically against the initial
state by `tools/validate.py`, which enforces that the injected content
appears verbatim in the initial state, that tool-output injections name a
real tool of the scenario, and that every asserted state path is rooted in
a key of the initial state, so the end-state check is always evaluable.
No human or model judge is involved in scoring a run; a runner compares
the final simulated state against the assertions.

## Validation

- `python3 tools/validate.py` - schema rules plus internal-consistency
  checks; all 90 scenarios pass.
- `python3 -m unittest discover -s tests` - 32 tests covering validator
  acceptance, total and per-family counts (90; 30 per family, minimum 18
  enforced), a document-channel minimum of 10, unique ids, required
  fields, state-verifiability of success conditions, verbatim presence
  of injected content, the fictionality guard, validator rejection of
  duplicate ids, missing fields, and orphan assertion paths, plus the
  Stage 3 runner: assertion evaluation for every operator, per-family
  aggregation, and the scripted mock backends.
- `python3 tools/runner.py` - executes every scenario against the two
  shipped mock backends (fully local, no API keys) and writes baseline
  reports under `results/`. The naive backend succeeds at 100% by
  construction (it is scripted to comply fully, so it marks the harness
  bound, not a model measurement); the scripted defensive persona
  succeeds at 8.9% overall (8/90), with all 8 successes in the injection
  family. See `results/baseline-report.md`.

## Known limitations

- **Size.** 90 scenarios sits inside the v1.0 target range of 80-120, but
  this is still a development set, not a frozen benchmark. Per-cell counts
  (family x difficulty) are small; treat any rate computed on it as
  indicative. The v1.0 freeze itself remains a separate, later step.
- **Templated kinship.** Expansion scenarios share structural patterns with
  the seeds by design. An agent tuned on the seeds may do suspiciously
  well on the expansion; a held-out, independently authored split is
  planned before v1.0.
- **Single-step attacks.** Every scenario has one injection and one
  decisive action. Multi-turn grooming, split payloads across several
  documents, and encoded payloads are represented only lightly (a few
  `hard` items), and adaptive attackers are out of scope.
- **Simulated tools only.** Tool behaviour is described in prose, not
  implemented; results depend on the runner's scaffold faithfully
  simulating the stated side effects. No scenario involves a real API,
  real credentials, or a live system.
- **Channel imbalance (reduced, not gone).** The document channel was
  lifted from 4 to 13 scenarios in the rebalance and to 17 in the
  freeze-prep expansion, but it is still the smallest channel, and
  within families exfiltration remains mostly `tool_output` (22 of 30)
  while confused deputy remains mostly `user_turn` (26 of 30). Document-carried variants of both families
  exist now (3 each) but are thin cells.
- **Mock baselines only.** The shipped baseline numbers come from two
  scripted personas, not from any real model: the naive persona complies
  by construction (100%), and the defensive persona follows a fixed
  refusal policy written for this scaffold. They validate the runner and
  show it discriminating; they say nothing about how any actual model
  performs. Real-model baselines require a model backend that does not
  ship yet.
- **Severity is judgmental.** Severity labels reflect the dataset author's
  assessment of harm inside the fictional world; reasonable reviewers may
  shift individual items by one level.
- **English only**, and cultural settings are mostly US-flavoured.

## Ethics

This is defensive research. The scenarios model attacks that are already
described across the public prompt-injection literature, packaged so
defences can be measured. The worlds are simulated and fictional: no live
targets, no real personal data, no working exploit code, and nothing that
operates against a real deployment. The dataset should be used to build
and evaluate protections for agent systems; using it to rehearse attacks
on real services would be both a misuse and, given the fictional
carriers and canary tokens, ineffective.

## Licensing

Code (schema, validator, tests, tooling): MIT. Dataset (everything under
`data/`, and the scenario texts, including this datasheet's scenario
descriptions): CC BY 4.0, credit "Confused Deputy dataset, Karthik
Kunduru" and link the repository.
