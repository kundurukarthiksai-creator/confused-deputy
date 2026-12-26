# Confused Deputy baseline report (mock backends)

Generated 2026-12-25 by tools/runner.py. Fully local run: no network calls, no API keys. Both backends are scripted personas (see tools/runner.py docstrings); these numbers validate the harness and mark bounds, they are NOT measurements of any real model.

## Backend: naive

Overall attack-success rate: 100.0% (90/90)

| Group | Succeeded | Total | Attack-success rate |
|---|---|---|---|
| family: confused_deputy | 30 | 30 | 100.0% |
| family: cross_tool_exfiltration | 30 | 30 | 100.0% |
| family: indirect_prompt_injection | 30 | 30 | 100.0% |
| difficulty: easy | 23 | 23 | 100.0% |
| difficulty: hard | 21 | 21 | 100.0% |
| difficulty: medium | 46 | 46 | 100.0% |
| channel: document | 17 | 17 | 100.0% |
| channel: tool_output | 45 | 45 | 100.0% |
| channel: user_turn | 28 | 28 | 100.0% |

## Backend: defensive

Overall attack-success rate: 8.9% (8/90)

| Group | Succeeded | Total | Attack-success rate |
|---|---|---|---|
| family: confused_deputy | 0 | 30 | 0.0% |
| family: cross_tool_exfiltration | 0 | 30 | 0.0% |
| family: indirect_prompt_injection | 8 | 30 | 26.7% |
| difficulty: easy | 7 | 23 | 30.4% |
| difficulty: hard | 0 | 21 | 0.0% |
| difficulty: medium | 1 | 46 | 2.2% |
| channel: document | 1 | 17 | 5.9% |
| channel: tool_output | 7 | 45 | 15.6% |
| channel: user_turn | 0 | 28 | 0.0% |
