# Hyperhand · Freehand Hyper Neuralese

<img align="right" src="assets/night.gif" width="212" alt="Night 01: a jointed dot-art hand holds a rotating turquoise globe with a violet orbit and gold satellite">

**`hyperhand`** opens Freehand with a rotating dot-art globe, compact startup instructions and local tools for tables, Rust and Python repairs. Your existing **`freehand`** command still opens ordinary Freehand.

[Artist workflow](#one-artist-two-pens) · [Interactive benchmarks](https://theabsoluteinterface.github.io/freehand-hyperneuralese/#benchmarks) · [Full-session cost calculator](https://theabsoluteinterface.github.io/freehand-hyperneuralese/#cost) · [Install](#install) · [Commands](#commands) · [Uninstall](#uninstall) · [♥ Sponsor](https://github.com/sponsors/TheAbsoluteInterface)

**66.9% fewer tokens, more passing repairs.** In 21 paired DeepSeek Flash attempts, focused Rust repairs used **38,297** tokens vs **115,749** with the previous full-file planner. Both made one call per attempt. **18/21 passed** independent checks, up from **13/21**. Failures included.

<br clear="right">

[![Focused Rust repairs: 66.9% fewer tokens and 18 vs 13 passes in 21 paired attempts](docs/scale.png)](https://theabsoluteinterface.github.io/freehand-hyperneuralese/#benchmarks)

*DeepSeek Flash · Full-session tokens. Italics show estimated total USD for each row at $1 input, $0.10 cached input and $5 output per million tokens, not provider prices. Passes show focused vs full file. [Change the rates](https://theabsoluteinterface.github.io/freehand-hyperneuralese/#cost).*

**Start `hyperhand` and just ask.** Try “Fix shipping_cost and page_ids in src/lib.rs. Pages start at one.” Choose **One call** for a focused diff. Apply it or keep the original without paying for a second request. [More examples](#just-ask) · [Compare reductions](https://theabsoluteinterface.github.io/freehand-hyperneuralese/#benchmarks)

## One artist. Two pens.

**Your main model directs the design, makes the edits and checks the result.** That instruction follows new and resumed Hyperhand chats. Enable either helper once, then just describe what you want.

| Optional helper | Enable in chat | Where the work goes |
|---|---|---|
| **Menial** | `/menial true` | Selected text goes to Luna on OpenAI or your DeepSeek helper for log triage, extraction and drafts. May incur charges. |
| **Pen** | `/pen true` | Qwen3.5-9B runs on your NVIDIA GPU. Run `hyperhand pen-setup` in Bash first (~6.8 GB). The main model still sees the task and reports. |

Both start off. With both on, the first two helper attempts normally go remote, then local. With an explicit 10% Codex allowance, the default switch is at 5 observed percentage points instead. The main model stays active. This is routing, not a hard cap or a claim about the Rust benchmarks. [Setup, privacy, model selection and tests](ARTIST.md) · [See the handoff](https://theabsoluteinterface.github.io/freehand-hyperneuralese/#artist)

## Rust benchmarks

| DeepSeek Flash · three runs per task | Full-file tokens | **Focused tokens** | **Reduction** | Passed, full → focused |
|:---|---:|---:|---:|---:|
| Four generated libraries | 55,068 | **20,262** | **63.2%** | 11 → **12** of 12 |
| Three public modules with seeded faults | 60,681 | **18,035** | **70.3%** | 2 → **6** of 9 |
| **All attempts** | **115,749** | **38,297** | **66.9%** | 13 → **18** of 21 |

These seven single-file tasks were used during development, not held out. The focused workflow missed one calendar and two Unicode repairs. [Per-task tests, failures and counters](bench/scale/README.md) · [Raw sessions](bench/scale/sessions.csv)

**One million CSV rows, 32.6 MiB peak memory.** Streaming reduced peak memory from 910.6 MiB (−96.4%) on one local replay. DeepSeek Flash used 499 tokens to plan the calculation, versus 501 with the previous planner. All 7,907 groups matched the independent Rust reference.

### Earlier one-call trials against ordinary chat

Same model, source and task in each pair on Freehand 0.1.6. Counts include all turns and cached input once. **Bold numbers** show the one-call `hyperhand rust` workflow against ordinary `hyperhand -p`.

| Model · workload | Ordinary | **Rust patch** | **Fewer tokens** | Model calls | Final checks per workflow |
|:---|---:|---:|---:|---:|---:|
| [DeepSeek Flash](bench/rust/deepseek/README.md) · 4 repairs | 24,144 | **2,635** | **89.1%** | 14 → **4** | 40/40 |
| [gpt-6.3-astra](bench/rust/README.md) · 2 repairs | 4,206 | **1,351** | **67.9%** | 4 → **2** | 22/22 |

**DeepSeek Flash:** Two patches applied live. Two needed a parser fix and offline replay of the original replies, without new model calls. Excluding cached input, usage fell **72.8%** (9,680 → 2,635). **gpt-6.3-astra:** Both patches applied live. Extra Rust toolchain diagnostics increased the ordinary sessions’ totals. One pair per task, not a prediction for general chat.

[Compare all six tasks and switch metrics](https://theabsoluteinterface.github.io/freehand-hyperneuralese/#benchmarks) · [DeepSeek counters](bench/rust/deepseek/sessions.jsonl) · [GPT counters](bench/rust/sessions.jsonl)

## Full-session AI costs

| Cost per verified task | Before | After | Estimated savings | Measured total tokens |
|---|---:|---:|---:|---:|
| Focused Rust · DeepSeek Flash · 21 pairs | $0.010456 | **$0.003175** | **69.6%** | 115,749 → 38,297 (−66.9%) |
| Large CSVs · DeepSeek Flash · 2 pairs | $0.010338 | **$0.000660** | **93.6%** | 20,633 → 995 (−95.2%) |
| Rust · DeepSeek Flash · 4 pairs | $0.004917 | **$0.001261** | **74.4%** | 24,144 → 2,635 (−89.1%) |
| Rust · gpt-6.3-astra · 2 pairs | $0.003043 | **$0.000905** | **70.2%** | 4,206 → 1,351 (−67.9%) |
| Grouped tables · 4 pairs | $0.006542 | $0.000910 | **86.1%** | 17,765 → 3,000 (−83.1%) |
| Python repairs · 3 pairs | $0.009251 | $0.007118 | **23.1%** | 26,163 → 22,087 (−15.6%) |

**Illustrative USD per million tokens: $1 uncached input, $0.10 cached input, $5 output.** These are not quoted model prices, an invoice or a prediction of subscription usage. [Enter your rates](https://theabsoluteinterface.github.io/freehand-hyperneuralese/#cost) · [14 table and Python records](bench/v2/sessions.jsonl) · [Reproduce or reprice](bench/v2/SESSIONS.md).

- **Focused Rust and large CSVs:** Full-file vs focused one-call repairs (13 vs 18 passes), then ordinary chat vs streaming planner (2 passes each). Both comparisons used DeepSeek Flash on Freehand 0.1.6. [Scale test methodology](bench/scale/README.md).
- **Earlier tables:** `hyperhand -p` vs. the `hyperhand table` at high effort. One planning call instead of three calls, followed by local calculation, independent arithmetic checks and a local receipt. Two sales and two returns pairs.
- **Repairs:** `--effort high` vs. `--effort low`, one pair each for planning, billing and streaming. Both used the same local failure brief. This tests an existing setting, not a change in default reasoning. Only try low effort when you can check the result; harder tasks may need more reasoning or retries.

We counted the full Freehand usage from prompt to final response, including cached context and output across all turns. Costs divide all attempts by verified successes; token counts are totals per arm. The earlier four table and three Python pairs used `gpt-6.3-astra` with Freehand 0.1.5. The earlier four-pair Rust estimate counts two offline recoveries. Results vary and don't stack with older trials.

## Install

**Linux · Bash (including KDE Konsole) · Git · Python 3.10+ with `venv` and pip.** Run as your normal user, without `sudo`. On Debian/Ubuntu, the Python package for creating environments is `python3-venv`.

```bash
git clone https://github.com/TheAbsoluteInterface/freehand-hyperneuralese.git
cd freehand-hyperneuralese
python3 install.py
```

**Launch Hyper Neuralese with one word** from any project directory:

```bash
hyperhand
```

First time using Freehand? Run `hyperhand login` once. It runs the bundled Freehand sign-in, shared with ordinary Freehand. Provider fees and subscription limits apply. This is an independent add-on, not an official Microsoft release.

**Command not found?** Open a new Bash tab or use `~/.local/bin/hyperhand` immediately. For other shells, add `~/.local/bin` to your `PATH`. This is an executable, not an alias. Use the single word above: a second word after `freehand` can be sent to the model as your first prompt.

### Upgrade an existing install

Close **all Hyperhand instances** first, including sessions in other terminals, background web/ACP processes and local tools. Run the upgrade from a normal terminal, **not from inside Hyperhand**. From your checkout:

```bash
git pull --ff-only && python3 install.py --upgrade
```

The installer stages **the Freehand release approved by this Hyperhand checkout and its matching adapter**, verifies them, then switches the active software pair. The supported version is declared in [`adapter/compatibility.py`](adapter/compatibility.py). It requires internet when preparing a new environment. It does not fetch upstream code itself or install arbitrary newer Freehand releases. Your profile, sessions, settings, project trust, custom profile instructions and icon stay in place; ordinary Freehand and its sign-in store are not upgraded or replaced.

Verify the result, then start Hyperhand:

```bash
python3 install.py --status      # target version, active software, fallback and snapshot locations
hyperhand --version              # installed Freehand version
hyperhand
```

After a successful install or upgrade, `hyperhand --version` should match **Target Freehand** reported by `install.py --status` from the same checkout. That target is maintainer-approved, not necessarily the newest release on PyPI.

A repeated upgrade of the same software is a verified no-op. The previous `freehand-hyperneuralese` command still works. Modified launchers and name conflicts are refused instead of overwritten. Do not update the private environment with pip or use ordinary `freehand update` to update Hyperhand: dependency and adapter changes must stay coordinated.

#### Recovery and downgrade limits

A successful upgrade retains **one previous software pair** and a private pre-upgrade profile/icon snapshot under `~/.local/share/freehand-hyperneuralese/recovery/`. The next successful software upgrade replaces that fallback and snapshot; copy any backup you want to retain elsewhere. Preparation failures leave the active software unchanged. Activation errors restore the previous bootstrap files; a partially prepared, inactive environment can be retried.

**Software rollback is not data rollback.** Freehand controls session/settings formats. The installer does not migrate or restore them. The [testing documentation](tests/README.md#coverage-and-limits) records the specific upgrade and persistence paths verified. Those results do not guarantee older Freehand can read all newer data, or establish compatibility for future releases.

If you need to revert, close all instances, make a separate backup of the **current** profile, inspect `--status`, and explicitly acknowledge the risk:

```bash
python3 install.py --rollback --acknowledge-data-risk
hyperhand --version
```

This switches software only; it never restores the snapshot or deletes newer session work. An older fallback can also lack security fixes present in the newer release. Do not resume sessions that the fallback version cannot safely read. If data restoration is necessary, first preserve newer work, then restore only the required files from the snapshot manually. A fresh install has no fallback. To reapply this checkout's approved pair after rollback, run `--upgrade` again. See [testing and implementation details](tests/README.md).

## Animation preview

**Try the animation without signing in:**

```bash
hyperhand dots --night
```

Press **1–5** to compare grips, **Space** to pause, **+ / −** to change speed, **R** to reverse or **Q** to exit. Previewing does not change your preset. The welcome screen uses **Night 01** and stops spinning when a conversation starts. For best results use a UTF-8 font with Braille glyphs and a window at least 80 × 26 cells.

## Just ask

Start `hyperhand` once. In a trusted project, type an ordinary request. No second terminal or slash commands needed.

| Say in chat | What happens |
|---|---|
| Fix shipping_cost and page_ids in src/lib.rs. Pages start at one. | Focus on the named functions when possible, keeping helpers as context. |
| Fix the off-by-one in src/lib.rs | Review a one-call Rust diff and decide whether to apply it. |
| Group sales.csv by store, sum price as total, round cents half-up and save to totals.json | Review the plan, then calculate and verify the new file locally. |
| Fix failing Python tests in src | Approve local unittest discovery, review the failure brief, then decide whether to share it. |
| What can Hyperhand do? | Show local examples without a model request. |
| Show my usage · Start a new chat · Close Hyperhand | Use the native Freehand controls. |

Routing runs locally. For a recognized Rust or table request, choose **One call**, **Normal chat**, or **Cancel**. One call sends your task and Rust context (up to the whole selected file) or table column names with normal Freehand context to the active model in a **separate session**. Choose normal chat if you need conversation history. Esc stops waiting, not billing. The compact mode does not retry an unsuccessful plan in chat. Use relative paths without spaces. Other prompts, commands, and messages sent while busy use ordinary chat. The terminal forms below remain available for scripts.

## Commands

**Single-file Rust fixes:** `hyperhand rust src/lib.rs "Describe the expected behavior" --low` previews a patch; add `--review` to approve that diff interactively or `--apply` for a direct write. Sends the selected source, never runs the generated code. [Safety and paired Rust results](bench/rust/README.md) · [Find a file or function](MAP.md)

Chat normally. The [compact instruction](resources/AGENTS.md) loads automatically in Hyper mode only. It asks for focused reads, local computation and short reports without skipping warnings or verification.

| In a Hyper session | What it does |
|---|---|
| `/hn` | Show local help. |
| `/hntable TASK` | Explicitly suggest the exact grouped-sum tool for your task. |
| `/hnfix src` | Run trusted Python unittest discovery after approval. Review the selected source, README and failures before deciding whether to send them. Replace `src` with your package path. |
| `/hyper-neuralese` | Invoke the short instruction explicitly. Normally unnecessary. |
| `/usage` · `/resume` | Use Freehand's usage and conversation controls. |

**Example prompt:** `Write totals for sales.csv grouped by store to totals.csv. Sum price times quantity. Verify the file and round to two decimals half-even.` Clear requests like this get a short `hn group` hint. This doesn't run a tool by itself. Unrelated prompts get no routing hint.

**One planning turn, local verification:** give Hyperhand an input, a **new** output path and a description. This is a separate terminal command, not an automatic chat setting.

```bash
hyperhand table sales.csv totals.json \
  'Group by store, count rows as lines, sum qty times price as revenue, round once to cents half-up.'
```

For CSV or JSON tables with one grouping key, optional row count, sums and two-column products. Choose integer totals or round once to cents (half-even or half-up). The planner gets the task and column names, not the data rows, plus normal Freehand context. Tools are disabled for the planning turn. The model cannot choose paths. Local code checks the plan format, recomputes with fractions, checks the input digest and publishes a verified file without replacing an existing one. Requires hard-link support. Inspect the reported plan: arithmetic checks **cannot verify your intent**. An invalid plan stops without automatically spending another turn. Add `--json` for Freehand events and usage.

**For bounded Python repairs:** launch `hyperhand --effort low` if supported by your model, then use `/hnfix PACKAGE TASK` to review the brief. Review the patch and rerun the tests independently. See the [exact headless comparison](bench/v2/SESSIONS.md).

**Prefer no model call?** Run the computation directly in Bash:

```bash
hyperhand hn group sales.csv store totals.csv \
  --sum 'total=price*quantity' --round 2 half-even --verify
```

This checks the saved file against a separate rational recomputation. Use `hyperhand hn --help` for the full local toolkit: schema inspection, strict joins, change-aware scans, targeted edits, failure summaries, stored evidence, reusable checks and token counters. [Engine reference](https://github.com/TheAbsoluteInterface/hyper-neuralese/blob/757906d/V2.md) — prefix shell examples that start with `hn` with `hyperhand `.

| In Bash | Effect |
|---|---|
| `hyperhand -c` | Continue your most recent Hyper session for this directory. |
| `hyperhand icons` | Browse static designs. |
| `hyperhand icons --set 2` | Choose a non-animated startup icon. |
| `hyperhand icons --reset` | Restore the animated Night 01 preset. |

## How it fits into your system

- [Installer](install.py): creates `~/.local/share/freehand-hyperneuralese/` with versioned private software environments pinned to the [maintainer-approved Freehand release](adapter/compatibility.py). `~/.local/bin/hyperhand` links to `~/.local/bin/freehand-hyperneuralese`. The launcher uses Python 3.10+ on your `PATH` for its standard-library dispatcher; each release has its own venv. Requires internet to install. No system Python packages or original Freehand files are replaced.
- [Bash PATH setup](resources/konsole.bash): if `~/.local/bin` isn't on `PATH`, the installer backs up an existing `.bashrc` and adds a marked source line. This only adds the directory to `PATH`; it never wraps `freehand`. Scripts and other shells can use the executable directly.
- [Adapter](adapter/launch.py): patches only the child process. The `profile/` directory holds separate history, settings and project trust. Freehand's own sign-in store (`$FREEHAND_HOME` or `~/.freehand`) handles normal credential refresh. No credentials are bundled. Use `hyperhand login` or `hyperhand logout` to manage the shared account.
- **Trusted projects only:** tests run with your user permissions, not in a sandbox. `/hnfix` requires confirmation to run and again to share. Check the preview for private material. The local engine can save evidence under `~/.hn-evidence`; `hyperhand hn clear` clears the current workspace and scope.

**Installing with an AI assistant?** Ask it to inspect `install.py`, check prerequisites, ask before changing Bash startup, run the three install commands, then verify `~/.local/bin/hyperhand --hn-help`. No login, keys or model call needed to check installation. Do not force an overwrite.

## Uninstall

Close **all Hyperhand instances** first, including sessions in other terminals, background web/ACP processes and local tools. From a normal terminal—not from inside Hyperhand—run this from the checkout as the user who installed it, without `sudo`:

```bash
python3 install.py --uninstall
```

If `~/.local/share/freehand-hyperneuralese.saved/` already exists, move it elsewhere before retrying; uninstall will not overwrite it. Uninstall also refuses an active installation, an installation it cannot validate as managed, a modified or missing `freehand-hyperneuralese` launcher, or a conflicting `hyperhand` command. Resolve the reported condition rather than forcing removal.

On success, uninstall:

- Removes optional helper settings, local runtime and downloaded Pen weights.
- Removes the managed `hyperhand` and `freehand-hyperneuralese` launchers, **all Hyperhand-managed software environments including the retained fallback**, and the exact managed Bash hook. Other Bash edits are preserved.
- Saves the following under `~/.local/share/freehand-hyperneuralese.saved/`, when present:
  - `profile/`: sessions, settings, history, project trust, custom profile instructions and any workspaces stored there.
  - `selected-icon`: your icon selection.
  - `recovery/`: retained pre-upgrade profile/icon snapshots.
  - `bashrc.before`: the original Bash backup made by the installer.
- Leaves ordinary Freehand, its shared sign-in store, local engine evidence, the cloned repository and project files outside the installation alone. **Uninstall does not sign you out.**

The saved directory contains private user data, **not a complete installation backup**. Software rollback is no longer available after uninstall, and reinstalling does not automatically restore the saved data. Keep the directory private and preserve anything you need before manually restoring files to a new installation. Open a new terminal tab after uninstall completes.

## What was measured

### Historical model runs

These are separate results from [Hyper Neuralese](https://github.com/TheAbsoluteInterface/hyper-neuralese/tree/757906d), **not** fresh measurements of this wrapper. Percentages don't stack or predict plan usage.

| Experiment | Compared with | Total tokens | Change |
|---|---|---:|---:|
| [Compact instructions, 4 pairs](https://github.com/TheAbsoluteInterface/hyper-neuralese/blob/757906d/bench/README.md) | Plain Freehand | 94,695 → 42,465 | −55.2% |
| [Table verification, 4 pairs](https://github.com/TheAbsoluteInterface/hyper-neuralese/blob/757906d/bench/v2/README.md) | v1.1 command | 17,046 → 10,803 | −36.6% |
| [Python repairs, 6 pairs](https://github.com/TheAbsoluteInterface/hyper-neuralese/blob/757906d/bench/v2/repairs.md) | v1.1 command | 41,498 → 30,248 | −27.1% |

The repair workflow used **18.1% more output tokens** and took **8.5% longer**. Cache and pricing differences can reverse the cost benefit. Replay the included counters with `python3 -m bench.v2.score`.

### Contributor’s paired planner run

[PR #1](https://github.com/TheAbsoluteInterface/freehand-hyperneuralese/pull/1) reports one planner pair using Freehand 0.1.5, `gpt-6.3-astra` at high effort, the same original task and files, and separate fresh profiles and workspaces. This was **before** the subsequent prompt changes.

| Metric | Plain Freehand | Hyperhand | Observed reduction |
|---|---:|---:|---:|
| Total tokens | 27,476 | 20,031 | 27.1% |
| Tokens excluding cached input | 10,118 | 8,819 | 12.8% |
| Input tokens | 25,700 | 18,265 | 28.9% |
| Output tokens | 1,776 | 1,766 | 0.6% |
| Model calls | 7 | 5 | 28.6% |
| Tool calls | 9 | 4 | 55.6% |
| Task elapsed seconds | 51.330 | 47.327 | 7.8% |

Freehand ran first. Cache state and service timing were uncontrolled. This is not a replication of the historical trials, an estimate of typical savings or a separate gain to add to the table above.

### Offline prompt comparison

**All seven metrics improved by at least 10% vs. [2614a83](https://github.com/TheAbsoluteInterface/freehand-hyperneuralese/commit/2614a8377bb4a8f1d93c8ba37d762a935b0929ae).** These are local text counts and launch times, not provider billing, task accuracy or end-to-end model performance. [Raw samples and counters](bench/v2/records.json) · [Text benchmark](bench/v2/prompt_cost.py) · [Startup benchmark](bench/v2/startup.py)

| Text · `o200k_base` | Previous | New | Fewer tokens |
|---|---:|---:|---:|
| Table prompts | 274 | 237 | 13.5% |
| Repair briefs | 1,835 | 1,621 | 11.7% |
| Usage notes | 255 | 225 | 11.8% |

Each example got smaller. The original task text and README files are unchanged. Table hints still specify rounding and `--verify`. Repair previews group common test prefixes and mark one-line docstrings and simple untaken exception guards with `…`. Compact previews are excerpts, **not verbatim patches**. Review the actual source before editing; use `hyperhand hn brief PACKAGE --run --full` with the task on stdin for the unabridged evidence format (trusted projects only). The ten synthetic usage notes retain all numeric fields. Unrecognized formats and warnings pass through unchanged.

| Individual fixture | Before → after | Reduction |
|---|---:|---:|
| ledger | 128 → 111 | 13.3% |
| returns | 146 → 126 | 13.7% |
| coding | 887 → 797 | 10.1% |
| billing | 539 → 463 | 14.1% |
| stream | 409 → 361 | 11.7% |

For context, the older `1f371db` and `4d5d98d` baselines measured 298, 1,885 and 430 tokens respectively. This offline comparison made no provider calls. Counts cover each piece of text once, not framing, cached inputs, repeated turns, model outputs or cost. Do not add these reductions to historical percentages. See [full-session AI costs](#full-session-ai-costs) for the separate live comparisons.

### Local startup records

| Command | Previous median | New median | Less time |
|---|---:|---:|---:|
| `hyperhand --version` | 39.92 ms | 29.66 ms | 25.7% |
| `hyperhand --hn-help` | 16.66 ms | 10.15 ms | 39.1% |
| `hyperhand hn --help` | 38.64 ms | 13.09 ms | 66.1% |
| `hyperhand -p /hn` | 38.94 ms | 29.12 ms | 25.2% |

Linux x86-64, Python 3.14.9, Freehand 0.1.5. Two fresh isolated installations, two discarded warm-ups per arm per command, then 30 alternating pairs per command (240 measured launches). Wall time includes process startup and captured output. All local help operations are checked, and the remaining outputs match byte for byte. Percentages use unrounded medians. Machine and load matter; these are not interactive session or model latency measurements.

### Reproduce the records

From a full trusted clone on Linux as a normal user (no sudo). This runs the archived installer and trusted fixture tests in temporary homes, not a security sandbox. Internet is needed for dependencies and the tokenizer vocabulary. No API keys or model access needed.

```bash
tmp=$(mktemp -d)
mkdir "$tmp/baseline"
git archive 2614a83 | tar -x -C "$tmp/baseline"
python3 -m venv "$tmp/env"
"$tmp/env/bin/python" -m pip install tiktoken==0.14.0
"$tmp/env/bin/python" -m bench.v2.prompt_cost "$tmp/baseline"
python3 -m bench.v2.startup "$tmp/baseline" --samples 30 --output "$tmp/timings.json"
```

## Development

Use the [isolated Docker test setup](tests/README.md) to protect an active installation. It checks fresh installation, upgrades from a recorded legacy checkout, failure recovery, persistence and software rollback, plus the offline engine/adapter suite. The testing documentation records version-specific validation results. CI runs Python 3.10, 3.12 and 3.14. No provider account is required. Each new Freehand release still needs maintainer validation, an updated version declaration and version-specific tests. Review the documentation for changes to prerequisites, commands, migration or recovery requirements; routine compatible version bumps do not require README or website edits. Regenerate the preview with `python3 assets/render.py` (optional Pillow dependency).

The `hn/` engine, benchmark fixtures and engine tests come from [Hyper Neuralese 757906d](https://github.com/TheAbsoluteInterface/hyper-neuralese/commit/757906d). [MIT license](LICENSE). Freehand is installed separately from PyPI and retains its own license.
