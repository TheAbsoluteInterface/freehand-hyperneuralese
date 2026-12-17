# Isolated installation and upgrade tests

## Docker (recommended on a workstation with an active Hyperhand installation)

From a full clone of this repository:

```bash
docker compose -f tests/compose.yaml run --build --rm tests \
  bash -c 'bash tests/install.sh && bash tests/upgrade.sh'
```

The image defaults to Python 3.12. To test another supported interpreter:

```bash
TEST_PYTHON_VERSION=3.10 docker compose -f tests/compose.yaml run --build --rm tests \
  bash -c 'bash tests/install.sh && bash tests/upgrade.sh'
```

Repeat with `3.14` for the CI matrix. The container runs as a non-root user, mounts
only the checkout read-only, drops Linux capabilities and has its own home.
No host home, installed Hyperhand, SSH agent, Docker socket or credentials are
mounted or passed through. Package installation requires network access; tests
require no provider account or paid model requests. Never add a real home or
credential mount to this setup.

Each shell test uses another temporary home (including a space in its name).
`tests/upgrade.sh` reads the exact legacy installer and software from commit
`1f371db16d8e3121c5c0d12dfd794266dbae1af9` with `git archive`; it never fetches or
changes the checkout. A shallow clone must acquire that history **before** running
the read-only container; CI uses `fetch-depth: 0`.

The container is removed when the command exits. Compose's named test image and
network may remain for reuse. Do not use global Docker pruning on a shared laptop;
remove only resources belonging to `hyperhand-contribution-tests` if desired.

## CI / disposable Linux account

With Python 3.10+, venv, pip, Git and Bash, as a normal user:

```bash
bash tests/install.sh
bash tests/upgrade.sh
```

The tests install only under temporary homes. Docker is an additional isolation
boundary, not required in CI. Do not run the installer itself against your real
home as part of acceptance testing.

## Coverage and limits

- Fresh install, name conflicts, direct launcher, shared-login command routing,
  print-mode help, local tools, Night animation, custom icons and uninstall.
- Exact recorded legacy installation → this checkout's approved Freehand release
  plus matching adapter; repeat upgrade, retained profile/icon, software fallback
  and preservation of newer work during acknowledged software rollback.
- Synthetic sessions created using the legacy Freehand session and runtime APIs,
  loaded and saved using the approved release, then loaded again using the legacy
  release. These exercise persistence APIs, **not** a guarantee for every session
  type, provider or future format migration.
- Unit failures for package installation, atomic write and activation, plus
  maintenance refusal for a legacy process and a managed runtime lock. A runner
  probe verifies that the shared lock survives `exec`.
- Adapter tests exercise rendering, routing, local review and sanitization.

Real-provider sign-in, a real interactive terminal interrupt/resume cycle, all
possible session formats, and crash/power-loss recovery are not established by
these tests. Existing filesystem data and external edits need their own backups.

### Recorded validation

The initial managed-upgrade contribution verified **Freehand 0.1.3 → 0.1.5**.
Synthetic sessions created with 0.1.3 were loaded and saved with 0.1.5, then loaded
again with 0.1.3, including newer synthetic work. The 64-test suite and complete
upgrade integration passed in GitHub CI on Python 3.10, 3.12 and 3.14.

These are historical results for that software pair, not a claim about untested
releases. Record newly verified version pairs separately rather than silently
relabeling these results when the approved version changes.

## Approving a new Freehand release

[`adapter/compatibility.py`](../adapter/compatibility.py) is the source of truth for
the approved version. Installation, adapter checks and `install.py --status` use
that declaration. README and website instructions explain the stable workflow and
point to the declaration or runtime output instead of duplicating its value.

A new version still requires maintainer compatibility review, an updated declaration,
updated version-specific test expectations/fixtures and recorded validation.
Review the documentation for changed prerequisites, commands, persistence migrations
or recovery limitations. A routine compatible version bump needs no README or
website edit; changes to the user contract do. Do not turn the exact pin into an
unbounded dependency or imply automatic compatibility with future upstream releases.

## Upgrade implementation notes

`adapter/compatibility.py` declares the approved Freehand version. Software is
prepared at its final `releases/<fingerprint>/` location because venv console
scripts contain absolute shebangs; a prepared venv must not be renamed.
A single atomic `.release-state.json` replacement activates the software pair.
The profile, custom profile instructions and icon live outside releases.

The stable runner holds a shared `.run.lock` across `exec`. Maintenance needs an
exclusive lock and also checks same-user `/proc` entries for legacy processes,
which predate the locking protocol. This legacy discovery is best-effort: a command
rooted in this installation or a matching profile environment identifies a process;
unreadable metadata on an unrelated process is not evidence of Hyperhand activity
and does not block maintenance. Command attribution still blocks a legacy instance
when its environment is private. Completely hidden legacy processes cannot be
identified reliably. All legacy instances must be closed; a legacy launcher started
concurrently cannot be made to participate retroactively. The shared lock remains
the primary protection for all new managed invocations.

Upgrades snapshot the profile and icon under private `recovery/before-upgrade-*/`
without following profile symlinks. No schema migration is performed by the
installer. A later successful upgrade prunes retired managed releases and keeps
one fallback and one pre-upgrade snapshot. Rollback swaps software pointers only
and requires an explicit acknowledgement of persistence risk. Snapshot restoration
is deliberately manual so newer work is never silently overwritten.


## Local website review (no publishing or installation)

The website is static content in `docs/`. Preview only that directory on the local
loopback interface, from this checkout:

```bash
python3 -m http.server 8765 --bind 127.0.0.1 --directory docs
```

Open `http://127.0.0.1:8765/` in your browser. Stop the server with Ctrl+C. This
requires no frontend build, Pages deployment, provider credentials or Hyperhand
installation changes. Do not serve the whole checkout or bind a review server to
all network interfaces.

Review desktop and narrow/mobile widths, with the upgrade and FAQ panels both
closed and expanded. Check that there is no horizontal page overflow, that all
copy buttons contain the intended commands, and that navigation, grip selection
and animation pause/resume still work. Review the benchmark qualifications,
installation side effects, trusted-test/privacy warnings and recovery/uninstall
limits against the README. Added copy can increase section height; it must not
change the site's styling or hide existing controls. Keep screenshots and temporary
browser profiles outside tracked source files (for example, under `.test-output/`).
