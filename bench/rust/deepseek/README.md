# Freehand 0.1.6 via Hyperhand · DeepSeek Flash

Four new, single-file Rust bugs. Both arms used Freehand's DeepSeek endpoint, `deepseek-flash`, thinking disabled, fresh homes, offline Cargo and the same source and contract per task. The baseline is Hyperhand's ordinary `-p` workflow, not unmodified upstream Freehand. [Protocol and Rust verifier](../README.md) · [session counters in run order](sessions.jsonl).

| Fixture | Ordinary | Rust patch | Fewer tokens | Public + hidden | Patch outcome |
|---|---:|---:|---:|---:|---|
| [Stock allocation](stock_alloc/README.md) | 4,135 | 711 | 82.8% | 4 + 5 | Live |
| [Recent keys](recent_keys/README.md) | 7,935 | 540 | 93.2% | 5 + 6 | Live |
| [Path cleanup](path_clean/README.md) | 8,555 | 857 | 90.0% | 5 + 5 | Offline recovery |
| [Byte runs](byte_runs/README.md) | 3,519 | 527 | 85.0% | 5 + 5 | Offline recovery |
| Combined | 24,144 | 2,635 | 89.1% | 19 + 21 | 2 live, 2 recovered |

All four ordinary runs succeeded. The original patch parser accepted two of four replies live. Two returned `["old","new"]` instead of `[["old","new"]]`. After adding single-pair support, we replayed **all four original responses** locally with no additional requests or AI edits. Both workflows then passed 40/40 checks each. In the counters `live_status` records the unmodified run; `verified` refers to the final offline Rust checks. No claim of four live successes with the updated parser.

Ordinary: 22,009 input (14,464 cached), 2,135 output, 14 model calls, 10 tool calls. Patch: 2,033 input (none cached), 602 output, 4 model calls, no tools. Totals count input plus output, including cache hits once. Excluding cached input entirely gives 9,680 vs 2,635 (72.8% fewer). Neither measure is a price or Codex allowance estimate. One pair per task, no repeated sampling. Do not compare these percentages directly with the earlier model's different tasks.

Each directory contains a broken `src/lib.rs`, public `tests/contract.rs`, manifest and task README. Keep `hidden.rs` outside model workspaces. DeepSeek drafted fixtures; faults were introduced and test expectations corrected before use. Both suites failed on every broken fixture and passed on the references before model trials. Fixture generation is excluded from session counters.
