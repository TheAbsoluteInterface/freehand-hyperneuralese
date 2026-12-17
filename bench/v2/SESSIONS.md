# Full-session cost measurements

[14 anonymous session records](sessions.jsonl) · [Offline scoring](cost.py) · [Live runner](live.py) · [Calculator](https://theabsoluteinterface.github.io/freehand-hyperneuralese/#cost)

Freehand 0.1.5, `gpt-6.3-astra`, ChatGPT sign-in. Each attempt used a fresh temporary home, profile, session and workspace. Shared sign-in, service behavior and provider caching were not independently controlled. Model outputs vary. No exclusions: all seven pairs completed, passed the independent checks and reported zero retries. No personal session text, account details, tool arguments or paths are published.

| Task | Pairs | Tokens before → after | Estimated USD per verified task | Reduction |
|---|---:|---:|---:|---:|
| Sales ledger | 2 | 8,492 → 1,482 | 0.0060200 → 0.0008730 | 85.5% |
| Returns | 2 | 9,273 → 1,518 | 0.0070645 → 0.0009470 | 86.6% |
| Planner | 1 | 10,986 → 9,118 | 0.0110633 → 0.0080210 | 27.5% |
| Billing | 1 | 8,648 → 7,273 | 0.0092025 → 0.0070713 | 23.2% |
| Stream | 1 | 6,529 → 5,696 | 0.0074866 → 0.0062606 | 16.4% |

## Reprice without a model call

From the repository root, set **illustrative USD per million** for ordinary input, cached input and output. There was no model-specific dollar quote or usage invoice. The subscription may use different accounting entirely.

```bash
python3 -m bench.v2.cost --input 1 --cached 0.10 --output 5
```

Use the final cumulative counters, not the sum of cumulative status lines. Each session contributes `(input_tokens − cached_tokens) × input rate + cached_tokens × cached rate + output_tokens × output rate`. Divide the sum over **all attempts** by one million and by the number completed and independently verified. No successes means no per-success estimate. Percentage changes use unrounded costs, not averages of percentages. The model's input already includes cached tokens; tool results count as input when the model receives them. The sample has no separate cache writes. Excludes local computation, subscription fees, fixed fees and any unreported charges. The runner rejects missing counters or unexpected cache writes instead of assigning zero cost. `seconds` covers the CLI subprocess, not fixture generation, preparing repair briefs or independent checks.

## What changed

**Grouped tables.** [e664e30](https://github.com/TheAbsoluteInterface/freehand-hyperneuralese/commit/e664e305044895c1bfbb5da84f0137161aa945d4) `hyperhand --json -p "$task"` vs `hyperhand table INPUT OUTPUT --json "$task"` with identical fixture tasks, high effort on both. Each fixture ran before/after, then after/before. The new workflow requires explicit paths; the baseline reads them in the same task text. In this sample all four baseline runs took three model turns and two tool calls each. The new workflow used one model turn per run. It returns a local receipt, not a model-written narrative. The runner checks the path and group count, source digest and exact outputs with separate fixture oracles ([ledger](ledger.py), [returns](returns.py)). This does not test open-ended spreadsheets.

**Python repairs.** Same baseline and candidate installs; the operative difference here is the existing effort flag. The model received the same locally generated brief per pair. High ran first for planner and stream; low ran first for billing. No change to the default. The runner checks unmodified tests, reruns public discovery and runs separate [fixture verifiers](../fixtures/) outside the project. Passing these examples does not guarantee equal quality elsewhere. In a trusted disposable project the equivalent commands for one arm are:

```bash
brief=$(hyperhand hn brief --run --include README.md -- PACKAGE < ../prompt.txt) || exit 1
# Inspect the brief before sending source and diagnostics to a model.
printf '%s\n' "$brief"
hyperhand --json --effort low -p "$brief"  # compare high in a separate fresh copy
```

## Optional live replication

**Consumes plan usage and lets the agent execute commands.** Run only with trusted checkouts and fixtures on a disposable Linux test account with no unrelated data or secrets. Temporary directories are not a sandbox. Requires a supported ChatGPT sign-in at the ordinary Freehand location and access to the tested model. Do not substitute a personal installation for a test home. Inspect the runner first. The two scripts below launch eight table and six repair sessions, not part of CI.

```bash
set -eu
root=$PWD
work=$(mktemp -d)
mkdir "$work/old" "$work/before" "$work/after"
git archive e664e305044895c1bfbb5da84f0137161aa945d4 | tar -x -C "$work/old"
env -i PATH=/usr/bin:/bin HOME="$work/before" LANG=C.UTF-8 python3 "$work/old/install.py"
env -i PATH=/usr/bin:/bin HOME="$work/after" LANG=C.UTF-8 python3 "$root/install.py"
python3 -m bench.v2.live "$work" "$work/tables.jsonl" --live
python3 -m bench.v2.live "$work" "$work/repairs.jsonl" --live --repairs
cat "$work/tables.jsonl" "$work/repairs.jsonl" > "$work/all.jsonl"
python3 -m bench.v2.cost --samples "$work/all.jsonl"
```
