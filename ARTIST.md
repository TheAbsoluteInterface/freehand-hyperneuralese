# One artist. Two pens.

The main model owns the composition, typography, color, interaction, edits and final checks. It can ask text-only helpers to sort through routine evidence. For example: **“Find the failing mobile layouts in this test report. Keep the title on two lines and check the result at phone and desktop widths.”** A helper can extract the failing widths. The main model chooses the fix and verifies the rendered page.

This is a standing instruction in normal Hyperhand chats, including resumed chats, not a second prompt you need to paste. The main model decides whether to delegate. Both helpers are optional and **off on a new installation**. Ordinary Freehand, offline tools and the dedicated one-call Rust/table planners do not acquire a second model call.

## Get started

[Install or upgrade Hyperhand](README.md#install), then run `hyperhand` as usual. Type `/menial` or `/pen` for status. The settings persist across chats. Restart an already-running client after upgrading.

| In chat | What changes |
|---|---|
| `/menial true` · `/menial false` | Enable or disable remote assistance and the paired router. A local Pen enabled separately can still work. |
| `/pen true` · `/pen false` | Enable the installed GPU helper or stop it. This does not disable Menial. |
| `/menial model gpt-6-luna` | Choose the OpenAI helper. Requires model access on the current plan or API account. |
| `/menial deepseek deepseek-flash` | Choose the helper for a DeepSeek session. Use an ID your account supports. |
| `/menial effort low` | Remote reasoning effort: `low`, `medium` or `high`, where supported. |
| `/menial split 50` | When paired, set the remote share from 0 to 100; the remainder routes locally. |
| `/menial slots 4` | Unbudgeted routing slots, 1–16. Not a cap on local calls. |

To disable all helpers, switch **both** off. Set preferences before the next task. No command is needed per delegation.

## Optional local setup

Linux x86-64, a compatible NVIDIA driver for CUDA 12.8, `nvidia-smi` at `/usr/bin/nvidia-smi`, curl, GNU tar, an 8 GB or larger GPU and at least 9 GB free disk are required by this preset. In Bash, run once:

```bash
hyperhand pen-setup
```

Confirm the ~6.8 GB download. The [setup script](adapter/pen_setup.py) checks SHA-256 digests for [llama.cpp b13604](https://github.com/ggml-org/llama.cpp/releases/tag/b13604), the CUDA runtime and [Unsloth Qwen3.5-9B UD-Q4_K_XL](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/tree/3885219b6810b007914f3a7950a8d1b469d598a5). These are third-party downloads, not bundled with Hyperhand. Review their terms before installing. The setup checks CUDA detection; it does **not** promise a particular speed. Re-running verifies existing weights. Now enter `/pen true` in Hyperhand.

Pen loads on demand over a private Unix socket. Leave at least 6,300 MiB free on the first GPU; actual needs vary. The server stops after about 90 idle seconds. `/pen` reports the last decode speed, not end-to-end latency. A busy GPU or an incomplete answer is a failed attempt, not permission to forward the same data remotely.

## How the handoff works

- **No explicit allowance:** by default, the first two helper attempts go remote, the rest local when paired. With only Menial enabled, the default is up to four remote attempts. Failed requests count. Pen alone has no remote route.
- **Explicit allowance:** with Menial enabled on a ChatGPT plan, say **“Use only 10% of the Codex usage on this task.”** With both helpers enabled at 50/50, an account meter starting at 36% used switches the helper to Pen at **41%** and stops further checked requests at **46%**. The main model still works in both phases. The quota is not divided into equal numbers of requests or tokens.
- **Meter limits:** needs a working Codex CLI signed into the same account. Hyperhand checks the five-hour account window before sends. Another session can move it. A request can overshoot before the meter refreshes. Missing, reset or backwards readings stop budgeted work. Only recognized wording activates this check; a percentage in a design brief is not a budget. No API spending limit, savings guarantee or hard quota cap.

## Privacy and verification

The main provider still sees the ordinary conversation, tool calls and returned reports, **including local results**. Do not pipe secrets. With Menial on, selected text (up to 32 KiB) and the delegated question can go to the active OpenAI or DeepSeek service and incur usage or charges. Built-in provider endpoints only; unsupported custom endpoints don't get a remote worker. No automatic cross-provider retries. Pen handles up to 128 KiB within four context windows. A helper gets no shell, project tools or independent editing loop. This is not a sandbox for the main model. Review generated changes and run checks in trusted projects.

Settings and counters live under `~/.local/share/freehand-hyperneuralese/{menial,pen}`. Temporary task state holds routing data, not the delegated input. Normal Freehand session and command logs still apply. Uninstall removes helper settings and downloaded weights. The existing [profile backup policy](README.md#uninstall) still applies.

### What we checked

With two test slots, Luna and local Qwen each returned `F27` from the same synthetic failed-job log in sequence. A direct Pen call extracted `E83` from another input. The 5/10-point transitions were tested with simulated meter readings. These checks demonstrate routing, **not** a reduction in total tokens or cost. The Rust numbers on the homepage are separate planner benchmarks.

### Code map

| Change | Start here |
|---|---|
| Persistent role and command wiring | [artist.py](adapter/artist.py) · [launch.py](adapter/launch.py) |
| Toggles, supported providers, per-turn lifecycle | [menial.py](adapter/menial.py) |
| Request parsing, meter and split | [menial_budget.py](adapter/menial_budget.py) |
| Text-only worker and dispatch | [menial_worker.py](adapter/menial_worker.py) · [hh-menial](resources/hh-menial) |
| GPU build, weights, chat template, speed guard | [pen_setup.py](adapter/pen_setup.py) · [pen_local.py](adapter/pen_local.py) · [hh-pen](resources/hh-pen) |
| Offline regression checks | [artist_checks.py](tests/artist_checks.py), run by [install.sh](tests/install.sh) with the installed Freehand interpreter |

Changing the local model requires updating the pinned download, model path and launch/chat options together. Recheck its memory use and accuracy on the target GPU. [Back to the file finder](MAP.md)
