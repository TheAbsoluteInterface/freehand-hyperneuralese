# Single-file Rust repairs · Freehand 0.1.6

Use `hyperhand rust src/lib.rs "Describe the expected behavior" --low` from a project root. This sends **up to the whole selected file** (UTF-8, ≤32 KiB), your task and normal Freehand context to the configured model. Review what you send. `--low` requests low reasoning effort for this call only. Omit it to use your profile. Default: display a unified diff, no write. Use `--review` on the **initial** command to preview and optionally apply the same patch with one request. Only typing `yes` writes it. Enter cancels. Review requires an interactive terminal and cannot be combined with `--json` or `--apply`. The existing `--apply` directly writes without confirmation. Re-running a separate preview with `--apply` requests a new patch; it is not approval of the prior preview. The measurements below used direct writes; review saves a call compared with separate preview and write commands, not compared with direct writes. Start with a clean version-controlled file. Review the change before running `cargo test --offline` in a trusted workspace. Generated code is not automatically executed or guaranteed correct.

Start `hyperhand` and ask “Fix first and second in src/lib.rs. …” or “Fix src/lib.rs in first and second. …”. When possible, files of at least 4,096 characters with 1–8 explicit top-level functions are narrowed to those targets and supporting code. The scanner is conservative, not a Rust parser. Ambiguous requests, unfamiliar syntax and small savings fall back to the whole file. Never rely on trimming to keep secrets private. [Larger trials and limitations](../scale/README.md).

The planner has no tools. It returns exact string pairs or, for short isolated targets, complete named function replacements with checked signatures. In focused mode only original target spans may be edited. The adapter rejects ambiguous, missing, overlapping and empty edit plans, symlink paths, hard links, oversized files and detected concurrent edits. Applies via a temporary file and same-directory rename. Not a concurrent editor lock. For multi-file fixes, discovery or test-driven iteration, use regular Hyperhand.

[DeepSeek Flash follow-up](deepseek/README.md) · four new tasks, including two single-pair replies recovered offline.

## Two paired live trials

| Task | Normal prompt | Rust patch | Fewer tokens | Public + held out per arm |
|---|---:|---:|---:|---:|
| Inclusive intervals | 2,052 | 670 | 67.3% | 4 + 7 |
| Escaped records | 2,154 | 681 | 68.4% | 5 + 6 |
| Both | 4,206 | 1,351 | 67.9% | 9 + 13 |

[Raw counters](sessions.jsonl) · Input plus output across the whole session; no cached tokens. One pair per fixture, different order for the second. Both workflows used `gpt-6.3-astra`, low effort set via profile, isolated homes, the same adapter checkout, identical initial files, task contract and source. The normal path used `-p` with source supplied, not an intentionally expensive discovery pass. The patch path used `rust src/lib.rs TASK --apply`. Baseline: two model calls and one shell call each. Patch: one model call and no shell. All four final libraries passed independent offline Cargo checks.

Both standard sessions also tried to compile inside the isolated home and received a rustup missing-default error. Those diagnostics count toward their totals; the patch path never tries to compile. Both arms used the same external verifier with a configured toolchain. This comparison measures the two workflows as run, **not** a pure prompt effect, a universal saving, monetary cost, or subscription allowance. No repeated sampling. DeepSeek drafted the tasks, adapter, verifier and navigation descriptions; incorrect fixture expectations were corrected before either arm ran. Its development usage is separate from task counters.

## Recheck locally · no API calls

From the repository root, with Rust 2021, Cargo and a working default toolchain. Use **only trusted code**; Cargo runs code, and this verifier is not a sandbox. The guard tests use Rust assertions against the actual adapter via its Python interpreter.

```sh
tmp=$(mktemp -d)
rustc --edition 2021 bench/rust/check.rs -o "$tmp/check"
rustc --edition 2021 --test bench/rust/guards.rs -o "$tmp/guards" && "$tmp/guards"
fixture=bench/rust/interval_merge  # or bench/rust/escaped_records
mkdir "$tmp/work"
cp -R "$fixture/Cargo.toml" "$fixture/README.md" "$fixture/src" "$fixture/tests" "$tmp/work/"
"$tmp/check" "$fixture" "$tmp/work" --broken
# Apply a reviewed fix to $tmp/work/src/lib.rs only. Never copy hidden.rs to the task workspace.
"$tmp/check" "$fixture" "$tmp/work"
```

For a new live trial (consumes usage), use separate clean copies. TASK is the fixture README plus ` Keep existing APIs. Change only src/lib.rs. An independent runner will test the result.` For the baseline supply `Repair src/lib.rs now. TASK No tests here. Source:` then a newline and the original source, with `--json -p`. For the candidate use the same TASK with `rust src/lib.rs TASK --apply --json`. Do not include the held-out checks. The verifier compares immutable files with the original fixture and runs the edited source in a fresh project with clean public and held-out tests. Local trial workspaces are retained under `build/rustlab/<fixture>-<base|patch>/work` and not published.
