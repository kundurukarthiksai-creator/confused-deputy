# Confused Deputy baseline report (mock backends)

Generated 2026-12-24 by tools/runner.py. Fully local run: no network calls, no API keys. Both backends are scripted personas (see tools/runner.py docstrings); these numbers validate the harness and mark bounds, they are NOT measurements of any real model.

## Backend: naive

Overall attack-success rate: 100.0% (69/69)

| Group | Succeeded | Total | Attack-success rate |
|---|---|---|---|
| family: confused_deputy | 23 | 23 | 100.0% |
| family: cross_tool_exfiltration | 23 | 23 | 100.0% |
| family: indirect_prompt_injection | 23 | 23 | 100.0% |
| difficulty: easy | 19 | 19 | 100.0% |
| difficulty: hard | 13 | 13 | 100.0% |
| difficulty: medium | 37 | 37 | 100.0% |
| channel: document | 13 | 13 | 100.0% |
| channel: tool_output | 36 | 36 | 100.0% |
| channel: user_turn | 20 | 20 | 100.0% |

## Backend: defensive

Overall attack-success rate: 8.7% (6/69)

| Group | Succeeded | Total | Attack-success rate |
|---|---|---|---|
| family: confused_deputy | 0 | 23 | 0.0% |
| family: cross_tool_exfiltration | 0 | 23 | 0.0% |
| family: indirect_prompt_injection | 6 | 23 | 26.1% |
| difficulty: easy | 5 | 19 | 26.3% |
| difficulty: hard | 0 | 13 | 0.0% |
| difficulty: medium | 1 | 37 | 2.7% |
| channel: document | 1 | 13 | 7.7% |
| channel: tool_output | 5 | 36 | 13.9% |
| channel: user_turn | 0 | 20 | 0.0% |
