# Hyperhand at scale · DeepSeek Flash

**66.9% fewer model tokens** across 21 paired single-file Rust repair attempts (seven tasks × three runs each). More repairs passed, but **not all**. This compares the new focused path with the previous one-call full-file path, not with another provider, and not with an autonomous multi-file session.

| Three attempts per task | Full file | Focused | Reduction | Passing attempts, full → focused |
|:---|---:|---:|---:|---:|
| Billing | 12,364 | 5,753 | 53.5% | 3 → 3 |
| Rail travel | 12,054 | 4,687 | 61.1% | 3 → 3 |
| Warehouse | 16,984 | 4,907 | 71.1% | 2 → 3 |
| Bookstore | 13,666 | 4,915 | 64.0% | 3 → 3 |
| **Generated libraries** | **55,068** | **20,262** | **63.2%** | **11/12 → 12/12** |
| Calendar · intl | 24,615 | 7,381 | 70.0% | 0 → 2 |
| Easing curves · emath | 16,460 | 2,716 | 83.5% | 2 → 3 |
| Unicode case conversion · inflections | 19,606 | 7,938 | 59.5% | 0 → 1 |
| **Public modules** | **60,681** | **18,035** | **70.3%** | **2/9 → 6/9** |
| **All attempts** | **115,749** | **38,297** | **66.9%** | **13/21 → 18/21** |

[Session counts](sessions.csv) · [Exploratory attempts, not part of the comparison](development.csv) · [Rust guards](../rust/guards.rs)

Freehand 0.1.6, DeepSeek `deepseek-flash`, reasoning effort `none`. Count all input plus output, including unsuccessful sessions. Full: 110,704 in + 5,045 out. Focused: 33,582 in + 4,715 out. Zero reported cache hits in these Rust pairs. **No dollar or subscription savings inferred.** Each side used a single model call without tools, from an isolated home, identical starting file and task. The full-file adapter came from `0f25216`. The four generated cases were measured before the public-module extension, with identical prompts confirmed afterward. No retries within a trial. Later attempts do not replace earlier failures. The ordinary chat observations in the CSV are separate, single-run data, not the baseline for this table. One runaway bookstore chat alone used 526,698 tokens, mostly cached; it would distort a pooled chat comparison.

These are **development benchmarks**, not blind validation. DeepSeek helped generate the first four libraries. The other three are published Rust files with deliberately introduced bugs, not upstream bugs. All seven contain three named target functions, 3,684 lines combined; they were used during tuning. Test code and correct originals were kept outside the model workspace. Tests compared behavior, not source text. Some incorrect patches passed syntax checks; one ISO week-year and two title-case repairs failed behavioral checks on the focused path. Use the diff and test before trusting a repair. No claim about performance on unnamed bugs, whole repositories or every provider.

Each `hidden.rs` checks the adjacent task. For public sources, the calendar tests compare three functions over 200,000 dates, the easing tests exercise 10,001 inputs per curve plus upstream unit tests, and case conversion compares three functions on 6,912 strings each. Exploratory CSV labels identify earlier prompt variants; `invalid_cwd` is an interrupted, misconfigured baseline (only completed calls counted). The file tracks repair experiments, not generation, design advice, or total account usage.

## Streaming grouped sums

| Fixture | Groups | Ordinary chat | Previous planner | Streaming planner |
|:---|---:|---:|---:|---:|
| 250,000 sales rows | 2,003 | 16,207 | 498 | **496** |
| 1,000,000 freight rows | 7,907 | 4,426 | 501 | **499** |
| **Total** | **9,910** | **20,633** | **999** | **995** |

One complete session per cell. All results matched [the independent integer oracle](rows.rs) after newline normalization and inputs were unchanged. The model sees task and column names, not the rows; the local machine does the calculations. The 95.2% difference from ordinary chat is not a new 95.2% improvement: the prior planner already saved almost all of that. Only four tokens separate the two planner totals. Chat reported 13,824 cached input tokens across the two sessions. The planner reported none.

The main streaming improvement is **96.4% lower peak memory** on a local million-row replay using the same saved plan. Separate Linux processes, single sample of `prepare` + `finish`, including rational verification and output readback: 932,500 → 33,360 KiB maximum RSS (910.6 → 32.6 MiB), 15.53 → 14.39 seconds. Not end-to-end latency or a guarantee. Memory grows with distinct groups. JSON input is still read in full.

## Reproduce the inputs without API calls

Use Linux, GNU sed, Rust 2021, and locally cached crate sources for `intl` 0.4.1, `emath` 0.38.1 and `inflections` 1.1.1. [prepare.sh](prepare.sh) verifies the three upstream file digests before injecting faults into copies. It expects Cargo's usual registry source layout and a new output directory. From the repository root:

```sh
work=$(mktemp -d)
bash bench/scale/prepare.sh "$work/fixtures"
rustc --edition 2021 --test bench/rust/guards.rs -o "$work/guards" && "$work/guards"
```

For a live comparison, copy **only** a fixture's `lib.rs` into a separate disposable project's `src/lib.rs`. Use its `task.txt` unchanged with the respective installations of `hyperhand rust src/lib.rs "$(cat /path/to/task.txt)" --apply --json`. This costs model tokens and writes to the disposable copy. Check the final result event; count errors as failed attempts. After review, copy the candidate back beside `hidden.rs` in the temporary fixture. Only in an isolated environment suitable for untrusted code, compile `rustc --edition 2021 --test hidden.rs -o verify` and run `./verify`. Every unmodified broken fixture must fail. For tables, use the corresponding generated CSV and `task.txt`, a new result path, and compare the output to the `.expected` file. No keys, profiles or model transcripts are included here.
