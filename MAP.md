# Hyperhand file finder

Start with `rg -i "keyword" MAP.md`. Open the linked card for symbol names and line anchors, then read only the relevant source. Cards are a snapshot, not startup instructions. Use symbol names if lines have shifted. No private profiles, build outputs, binary assets or font files included.

Chat: `adapter/concentrate.py` → Rust: `adapter/rust_patch.py` → `adapter/table_plan.py:request` → `bench/rust/check.rs`. Runtime: `resources/runner.py` → `adapter/launch.py`. Installation: `install.py`. Site: `docs/index.html` + `docs/app.js`.


**Artist workflow:** [Setup, routing and file map](ARTIST.md#code-map) → `adapter/artist.py`, `menial.py`, `menial_budget.py`, `menial_worker.py`, `pen_local.py`, `pen_setup.py` · `resources/hh-menial`, `resources/hh-pen` · `tests/artist_checks.py` · `docs/index.html#artist`.

## .github

- [`.github/FUNDING.yml`](file-guide/.github/FUNDING.yml.md) — GitHub funding configuration naming TheAbsoluteInterface sponsor account.
- [`.github/workflows/test.yml`](file-guide/.github/workflows/test.yml.md) — Install and upgrade CI workflow triggers, permissions, and jobs.

## Root

- [`README.md`](README.md) — Project README introducing Freehand Hyper Neuralese and banner image.

## adapter

- [`adapter/concentrate.py`](file-guide/adapter/concentrate.py.md) — Plain-language routing, isolated planning and review.

- [`adapter/axis_hands.py`](file-guide/adapter/axis_hands.py.md) — Five alternate static ASCII hand silhouettes sharing Axis 04 fingertip.
- [`adapter/axis_spin.py`](file-guide/adapter/axis_spin.py.md) — Axis 04 globe and tilted orbit animation preview frames.
- [`adapter/coding.md`](adapter/coding.md) — Coding session template for the approved upstream prompt fingerprint.
- [`adapter/compatibility.py`](file-guide/adapter/compatibility.py.md) — Freehand runtime pin and release-relative data root.
- [`adapter/globe_grips.py`](file-guide/adapter/globe_grips.py.md) — Five short-grip dot studies on Gravity 74 by 72 canvas.
- [`adapter/gravity_dots.py`](file-guide/adapter/gravity_dots.py.md) — Original Gravity dot-pose encoding at two columns four rows per cell.
- [`adapter/help.txt`](file-guide/adapter/help.txt.md) — Offline command list including Rust and grouped table shortcuts.
- [`adapter/hn_globe.py`](file-guide/adapter/hn_globe.py.md) — Local ASCII-only welcome mark builders for terminal installation display.
- [`adapter/icon_studies.py`](file-guide/adapter/icon_studies.py.md) — Ten original ASCII icon studies with brace-delimited globe ink settings.
- [`adapter/launch.py`](file-guide/adapter/launch.py.md) — Route commands, choose prompts, compact usage and stop invalid-prompt retries.
- [`adapter/local.py`](file-guide/adapter/local.py.md) — Launcher for pinned local engine isolating project module imports.
- [`adapter/night_grips.py`](file-guide/adapter/night_grips.py.md) — Named night grip hand studies for banner frame generation.
- [`adapter/rust_patch.py`](file-guide/adapter/rust_patch.py.md) — Single-file Rust patch validation, diff preview and guarded atomic replacement.
- [`adapter/table.md`](adapter/table.md) — Tool-free JSON planner system template shared by tables and Rust.
- [`adapter/table_plan.py`](file-guide/adapter/table_plan.py.md) — Tool-free request shared with Rust; grouped-sum validation and verified publishing.
- [`adapter/veil_grips.py`](file-guide/adapter/veil_grips.py.md) — Five dot-art hand studies sharing original globe and ring frames.

## assets

- [`assets/render.py`](file-guide/assets/render.py.md) — Optional Pillow script regenerating README animation loop without fonts or profiles.

## bench

- [Scale benchmarks](bench/scale/README.md) — Seven Rust fixtures (`task.txt`, `hidden.rs`), public module preparation (`prepare.sh`), CSV generator and integer oracle (`rows.rs`), release counts (`sessions.csv`) and tuning log (`development.csv`).

- [`bench/fixtures/billing/project/README.md`](bench/fixtures/billing/project/README.md) — Billing fixture README documenting calendar-based charge inputs and integer cents.
- [`bench/fixtures/billing/project/billing/__init__.py`](file-guide/bench/fixtures/billing/project/billing/__init__.py.md) — Billing package exports charge and periods for integer-cent subscription calculations.
- [`bench/fixtures/billing/project/billing/invoice.py`](file-guide/bench/fixtures/billing/project/billing/invoice.py.md) — Invoice charge implementation using date and Fraction over billing periods.
- [`bench/fixtures/billing/project/billing/periods.py`](file-guide/bench/fixtures/billing/project/billing/periods.py.md) — Billing period enumeration using calendar month ranges and date arithmetic.
- [`bench/fixtures/billing/project/tests/test_billing.py`](file-guide/bench/fixtures/billing/project/tests/test_billing.py.md) — Billing calendar unit tests for charge and periods behavior.
- [`bench/fixtures/billing/prompt.txt`](file-guide/bench/fixtures/billing/prompt.txt.md) — Fixed repair task instructions for the billing benchmark.
- [`bench/fixtures/billing/verify.py`](file-guide/bench/fixtures/billing/verify.py.md) — Independent day-by-day billing oracle computing with common integer denominator.
- [`bench/fixtures/coding/project/README.md`](bench/fixtures/coding/project/README.md) — Task Planner README describing standard-library dependency-aware batch task planning package.
- [`bench/fixtures/coding/project/taskplanner/__init__.py`](file-guide/bench/fixtures/coding/project/taskplanner/__init__.py.md) — Task planner package exports deterministic dependency-aware models and loading utilities.
- [`bench/fixtures/coding/project/taskplanner/cli.py`](file-guide/bench/fixtures/coding/project/taskplanner/cli.py.md) — Command-line entry point parsing arguments and loading JSON tasks.
- [`bench/fixtures/coding/project/taskplanner/loader.py`](file-guide/bench/fixtures/coding/project/taskplanner/loader.py.md) — load_tasks loads task definitions from JSON files and paths.
- [`bench/fixtures/coding/project/taskplanner/models.py`](file-guide/bench/fixtures/coding/project/taskplanner/models.py.md) — Task dataclass model and related typed data structures.
- [`bench/fixtures/coding/project/taskplanner/planner.py`](file-guide/bench/fixtures/coding/project/taskplanner/planner.py.md) — Dependency-aware task planning and total duration computation over tasks.
- [`bench/fixtures/coding/project/tests/test_public.py`](file-guide/bench/fixtures/coding/project/tests/test_public.py.md) — Public planner tests invoking JSON CLI subprocesses with temporary files.
- [`bench/fixtures/coding/prompt.txt`](file-guide/bench/fixtures/coding/prompt.txt.md) — Fixed repair task instructions for the coding benchmark.
- [`bench/fixtures/coding/tasks.json`](file-guide/bench/fixtures/coding/tasks.json.md) — Planner example inputs for dependency-aware scheduling.
- [`bench/fixtures/coding/verify.py`](file-guide/bench/fixtures/coding/verify.py.md) — Hidden objective verifier invoking project path from benchmark root.
- [`bench/fixtures/stream/project/README.md`](bench/fixtures/stream/project/README.md) — Stream fixture README specifying lazy line iteration over arbitrary byte chunks.
- [`bench/fixtures/stream/project/stream/__init__.py`](file-guide/bench/fixtures/stream/project/stream/__init__.py.md) — Stream package exposes lines through reader module export list.
- [`bench/fixtures/stream/project/stream/reader.py`](file-guide/bench/fixtures/stream/project/stream/reader.py.md) — Lazy lines iterator converting arbitrary byte chunk iterable into strings.
- [`bench/fixtures/stream/project/tests/test_reader.py`](file-guide/bench/fixtures/stream/project/tests/test_reader.py.md) — Stream reader unit tests for lines iterator behavior.
- [`bench/fixtures/stream/prompt.txt`](file-guide/bench/fixtures/stream/prompt.txt.md) — Fixed repair task instructions for the stream benchmark.
- [`bench/fixtures/stream/verify.py`](file-guide/bench/fixtures/stream/verify.py.md) — Independent whole-string stream oracle with consumption probes and randomized checks.
- [`bench/rust/README.md`](bench/rust/README.md) — Rust command, measured counters, limitations and offline replay steps.
- [`bench/rust/check.rs`](file-guide/bench/rust/check.rs.md) — Audit edits, rebuild in isolation and run Cargo integration suites.
- [`bench/rust/deepseek/`](bench/rust/deepseek/README.md) — DeepSeek Flash counters, live vs replay status and four Rust fixtures.
- [`bench/rust/escaped_records/Cargo.toml`](file-guide/bench/rust/escaped_records/Cargo.toml.md) — Dependency-free Rust 2021 fixture manifest: escaped records.
- [`bench/rust/escaped_records/README.md`](bench/rust/escaped_records/README.md) — Public behavior contract for the repair prompt: escaped records.
- [`bench/rust/escaped_records/hidden.rs`](file-guide/bench/rust/escaped_records/hidden.rs.md) — Held-out checks; never send to the repair session: escaped records.
- [`bench/rust/escaped_records/src/lib.rs`](file-guide/bench/rust/escaped_records/src/lib.rs.md) — Intentionally broken Rust repair target: escaped records.
- [`bench/rust/escaped_records/tests/contract.rs`](file-guide/bench/rust/escaped_records/tests/contract.rs.md) — Visible Cargo tests for the public behavior: escaped records.
- [`bench/rust/guards.rs`](file-guide/bench/rust/guards.rs.md) — Rust assertions for reversed, ambiguous and overlapping edit snippets.
- [`bench/rust/interval_merge/Cargo.toml`](file-guide/bench/rust/interval_merge/Cargo.toml.md) — Dependency-free Rust 2021 fixture manifest: interval merge.
- [`bench/rust/interval_merge/README.md`](bench/rust/interval_merge/README.md) — Public behavior contract for the repair prompt: interval merge.
- [`bench/rust/interval_merge/hidden.rs`](file-guide/bench/rust/interval_merge/hidden.rs.md) — Held-out checks; never send to the repair session: interval merge.
- [`bench/rust/interval_merge/src/lib.rs`](file-guide/bench/rust/interval_merge/src/lib.rs.md) — Intentionally broken Rust repair target: interval merge.
- [`bench/rust/interval_merge/tests/contract.rs`](file-guide/bench/rust/interval_merge/tests/contract.rs.md) — Visible Cargo tests for the public behavior: interval merge.
- [`bench/rust/sessions.jsonl`](file-guide/bench/rust/sessions.jsonl.md) — Anonymous 0.1.6 paired Rust repair usage, in run order.
- [`bench/v2/SESSIONS.md`](bench/v2/SESSIONS.md) — Session-cost measurement documentation linking anonymous records, offline scoring, live runner.
- [`bench/v2/billing.json`](file-guide/bench/v2/billing.json.md) — Archived billing measurements used by the offline comparator.
- [`bench/v2/coding.json`](file-guide/bench/v2/coding.json.md) — Archived coding measurements used by the offline comparator.
- [`bench/v2/cost.py`](file-guide/bench/v2/cost.py.md) — Reprices complete session counters at illustrative USD per million tokens.
- [`bench/v2/ledger.json`](file-guide/bench/v2/ledger.json.md) — Archived ledger measurements used by the offline comparator.
- [`bench/v2/ledger.py`](file-guide/bench/v2/ledger.py.md) — Generates and scores fresh exact-decimal ledger tasks using integer oracle.
- [`bench/v2/live.py`](file-guide/bench/v2/live.py.md) — Opt-in live paired-session runner for trusted test installations and usage consumption.
- [`bench/v2/prompt_cost.py`](file-guide/bench/v2/prompt_cost.py.md) — Offline model-bound text comparison against trusted trees, not provider usage.
- [`bench/v2/records.json`](file-guide/bench/v2/records.json.md) — Local text and startup benchmark samples, not session costs.
- [`bench/v2/returns.json`](file-guide/bench/v2/returns.json.md) — Archived returns measurements used by the offline comparator.
- [`bench/v2/returns.py`](file-guide/bench/v2/returns.py.md) — Signed-value fixture generating and verifying returns against integer-tenths oracle.
- [`bench/v2/score.py`](file-guide/bench/v2/score.py.md) — Offline replay scoring with weighted display summaries from repository root.
- [`bench/v2/sessions.jsonl`](file-guide/bench/v2/sessions.jsonl.md) — Fourteen historical session usage counters for table and repair comparisons.
- [`bench/v2/startup.py`](file-guide/bench/v2/startup.py.md) — Interleaves four offline CLI commands across two isolated trusted installations.
- [`bench/v2/stream.json`](file-guide/bench/v2/stream.json.md) — Archived stream measurements used by the offline comparator.

## docs

- [`docs/scale.png`](docs/scale.png) — Full-file vs focused Rust chart for the GitHub overview.

- [`docs/app.js`](file-guide/docs/app.js.md) — Benchmark metrics and session pricing.
- [`docs/credits.txt`](file-guide/docs/credits.txt.md) — Sources and attribution for website artwork and fonts.
- [`docs/night.png`](docs/night.png) — Website sprite sheet from the CLI Night 01 frames, generated by `assets/render.py`.
- [`docs/index.html`](file-guide/docs/index.html.md) — Public landing page, install instructions, session calculator and records.
- [`docs/rust-benchmarks.svg`](docs/rust-benchmarks.svg) — README chart with paired session counts and trial caveats.
- [`docs/mark.svg`](file-guide/docs/mark.svg.md) — Website vector icon.
- [`docs/style.css`](file-guide/docs/style.css.md) — Documentation stylesheet defining Space font faces and page styling.

## hn

- [`hn/__init__.py`](file-guide/hn/__init__.py.md) — Package docstring for optional local operations without provider or network.
- [`hn/__main__.py`](file-guide/hn/__main__.py.md) — Small dispatcher importing selected table or operation family entry point.
- [`hn/_runner.py`](file-guide/hn/_runner.py.md) — Result and TracedResult child runner for approved trusted checks.
- [`hn/checks.py`](file-guide/hn/checks.py.md) — Approved operation check execution using data recipes, never shell commands.
- [`hn/data.py`](file-guide/hn/data.py.md) — Strict local table operations for unique reads, grouping, joins without expression inference.
- [`hn/debug.py`](file-guide/hn/debug.py.md) — Failure-focused unittest function selection and compact debug fragments without frame values.
- [`hn/evidence.py`](file-guide/hn/evidence.py.md) — Shadow reduction of complete verbose UTF-8 unittest logs, never a verdict.
- [`hn/meter.py`](file-guide/hn/meter.py.md) — Anonymous counter extraction and stage comparison without replaying text, paths, arguments.
- [`hn/workspace.py`](file-guide/hn/workspace.py.md) — Bounded trusted local workspace snapshots, fingerprints, scanning, archives, diffs, and edits.

## Root

- [`install.py`](file-guide/install.py.md) — User-level Hyperhand installation, upgrade, rollback, status, and uninstall maintenance without altering Freehand.

## resources

- [`resources/AGENTS.md`](resources/AGENTS.md) — Agent guidance for targeted read, work plus verification batches and delta replies.
- [`resources/hn`](file-guide/resources/hn.md) — Shell wrapper setting HN_SCOPE and locating managed Hyper Neuralese root.
- [`resources/hntable.md`](resources/hntable.md) — Table command prompt for exact grouped CSV or JSON sums with independent readback.
- [`resources/hyper-neuralese.md`](resources/hyper-neuralese.md) — Skill metadata targeting minimal turns, context usage, and replies.
- [`resources/konsole.bash`](file-guide/resources/konsole.bash.md) — Shell PATH setup exposing user executables without redefining or intercepting Freehand.
- [`resources/launcher`](file-guide/resources/launcher.md) — Managed launcher executing runner.py through isolated Python from installed root.
- [`resources/runner.py`](file-guide/resources/runner.py.md) — Stable dispatch runner selecting valid active release under shared invocation lock.

## tests

- [`tests/test_concentrate.py`](file-guide/tests/test_concentrate.py.md) — Natural chat routing and consent tests.

- [`tests/README.md`](tests/README.md) — Isolated installation and upgrade test documentation including Docker recommendation.
- [`tests/compose.yaml`](file-guide/tests/compose.yaml.md) — Isolated container service definitions for installer checks.
- [`tests/docker/Dockerfile`](file-guide/tests/docker/Dockerfile.md) — Docker test image based on slim Python with git.
- [`tests/install.sh`](file-guide/tests/install.sh.md) — Isolated install test script using temporary directory from repository root.
- [`tests/persistence.py`](file-guide/tests/persistence.py.md) — Synthetic session load and save checks without credentials or model connection.
- [`tests/test_adapter.py`](file-guide/tests/test_adapter.py.md) — Prompt gating, command routing, usage formatting and rejection behavior.
- [`tests/test_debug.py`](file-guide/tests/test_debug.py.md) — Debug feature tests covering calculation examples, weighting, and passed-only filtering.
- [`tests/test_evidence.py`](file-guide/tests/test_evidence.py.md) — Evidence and telemetry checks using JSON fixtures and unittest cases.
- [`tests/test_installer.py`](file-guide/tests/test_installer.py.md) — Installer filesystem and failure-path tests avoiding the calling user's real installation.
- [`tests/test_operations.py`](file-guide/tests/test_operations.py.md) — Operations tests spanning projects, tables, workspace, and signed-unit computations.
- [`tests/test_table_plan.py`](file-guide/tests/test_table_plan.py.md) — Table planning tests for plans and costs using temporary JSON inputs.
- [`tests/upgrade.sh`](file-guide/tests/upgrade.sh.md) — Upgrade test script installing old checkout then upgrading with current checkout.
