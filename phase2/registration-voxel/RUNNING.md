# Reproducing the registered creator condition

Read PROTOCOL.md first. This package captures the instructions, starter lockfile, scoring criteria, scoped project tools and paired creator process. It contains no previous creation, provider session, deployment credential or private engine package. The original observation scripts are published alongside the individual builds as they are reviewed.

## Environment

The host was an Apple silicon Mac. The launcher uses the macOS sandbox, the Homebrew executables in /opt/homebrew/bin and system utilities. For a different operating system, port and test the isolation boundary and report that run separately. Use separate, ordinary developer accounts with authorized Codex and Virtual Matter access. Check your own usage and project limits. Two model sessions run together. Full execution consumes significant subscription capacity and creates hosted projects. The published protocol records the original exact versions. If a hosted revision disappears, keep a separate condition identifier.

Use a clean checkout of this extracted package, outside the folder that will contain the agent workspaces. Install Codex CLI 0.178.0, Node.js 20.20.2 and npm 10.8.2, then use an ordinary login with support for the registered model. Use Python 3.12. We ran the following setup with an empty private work directory. The creator shell cannot access the benchmark checkout or the parent project state. Test that isolation with a harmless sentinel outside your workspace before using any creator.

```sh
umask 077
export MB_ROOT="$(mktemp -d "$HOME/mb-sessions-XXXXXXXX")"
mkdir -p "$MB_ROOT/tools"
python3.12 -m venv .venv
.venv/bin/python -m pip install playwright==1.59.0 websockets==17.3
.venv/bin/python -m playwright install chromium
npm install --prefix "$MB_ROOT/tools" --ignore-scripts --no-audit --no-fund --save-exact virtualmatter@0.10.0
codex --version
codex login status
"$MB_ROOT/tools/node_modules/.bin/virtualmatter" login
```

Sign in only in the official CLI. The authenticated account is used by the orchestrator and its project-scoped CLI, outside the agent workspace. Do not copy tokens or permit a fork to read the host home directory. Review every script before running it. Run generated web content only in an isolated browser. If a sandbox or service fails, preserve the failure and diagnose it before proceeding.

## One pair

The first command below provisions a new web project and a real hosted EU editor on your account. The second runs the matched Lighthouse attempts. Each launch refuses an already started slot. Use a fresh project name on a private copy if a project already exists. Report the configuration difference. Check disk space for starter assets, raw activity and screenshots.

```sh
.venv/bin/python prepare.py l01
.venv/bin/python run.py l01 1
```

Use e03, e04 or e05 for The Evolving World, v01 through v03 for The Fishing Village or l01 through l03 for The Lighthouse. The prior studies occupy e01 and e02. Test both a phone viewport and desktop input. The preview and guest tools accept device values of portrait, landscape or desktop. The tap and swipe actions use game coordinates, including an optional second contact for simultaneous walking and turning. Keep the same MB_ROOT for a continuing project. For a town, freeze a copy of the exact work files, use an independent copy of the synced mirror to retrieve any engine-saved assets, capture both perspectives, and test the current and earlier requirements on each side. Store the observation evidence locally. After review write the verdicts and evidence references as review.json inside each corresponding telemetry/turn-01 directory. Then run the paired launcher with the same slot and request 2. Repeat through request 10. The next prompt must remain hidden from the creator until that checkpoint is complete.

At every turn inspect the assigned construction medium separately from playability. The public `medium.py` contains the two environment instructions. Use the read-only `inspection.lua` function in the hosted server with the measured world-space positions for your own trial. Compare components, source and visible features, including any client-side geometry. In Three.js inspect the actual rendered scene, source and mesh intersections. Keep raw diagnostic data private until reviewed.

Review the original per-turn prompt, allocation, result, change manifest, version hashes and category ledger. Raw logs may contain local paths, private editor URLs or proprietary materials. Keep those, generated starter files and account configuration out of any public bundle. Publish only audited generated source, public play links, neutral metrics, control inputs, replay scripts, unedited screenshots and checksums. For independent submissions follow the repository contribution guide and open a pull request from your fork. Report the model and service revisions, changes to the protocol, failure cases and any human help. Never send provider keys or deployment access.
