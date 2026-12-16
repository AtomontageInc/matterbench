# Platform setup and related work · 16 December 2026

The benchmark can run on a new machine without engine source, company repositories or an existing developer account. See [the onboarding audit](docs/ONBOARDING.md) for reproduction risks.

## Dependencies that change the experiment

- [Virtual Matter developers](https://virtualmatter.ai/developers) and [the public agent guide](https://virtualmatter.ai/AGENTS.md) document a hosted authoritative simulation, server-side voxel edits, Lua 5.4 behaviors, explicit replication, script hot reload, editor mirrors, a CLI and MCP. A CLI-created private editor, a current play server and verified guest access are three different outcomes. A share link alone proves none of the last two. The initial setup used CLI 0.6.8. The [npm package](https://www.npmjs.com/package/virtualmatter) resolved to 0.10.0. Pin and record the CLI used. A mirrored SDK and running server version can differ. This inspection did not establish runtime success, synchronized input, billing terms or publication.
- [Three.js](https://threejs.org/) provides rendering. Controllers, game state, a network transport and hosting must be accounted for separately. Use isolated web rendering and expose supplied infrastructure. An offline control can exercise the pipeline without a hosted world or model credentials.
- A published gallery shows recorded evidence and local replays. Hosted trials need designated disposable infrastructure and explicit operator opt-in. Paid trials require a budget and versioned price basis.

A later [clean-profile adapter test](docs/ONBOARDING.md#a-failure-caught-with-the-real-cli) reproduced non-JSON progress output during `make --json` from 0.6.8 using the published CLI and simulated service replies. The runner handles the known prefix and validates the editor identity. Emit a single parseable record even when the mirror step fails.

## Precedents and decisions

- [Skycoin CX Game Bench](https://github.com/skycoin/skycoin-cx-game-bench) and its [playable gallery](https://skycoin.github.io/skycoin-cx-game-bench/) put prompts, play, source, traces and results within reach. Its browser liveness checks can admit an unplayable drawing. Keep reference work distinct, add behavior tests, and preserve failures.
- [SWE-bench](https://www.swebench.com/SWE-bench/guides/evaluation/) isolates replay against tests. [WebArena](https://arxiv.org/abs/2307.13854) checks achieved states. [OSWorld](https://osworld-v1.xlang.ai/) pairs initialized environments with execution-based evaluators. [Anthropic's evaluation guide](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) distinguishes outcomes from transcripts, harnesses from models and repeated trials from one success. Use external probes, versioned setup, auditable evidence and human calibration.
- MatterBench records paired camera views, additional diagnostic views and append-only call accounting. It separates pairwise visual critique from creation. Avoid hidden carry-over between trials, best-only reporting, substituting zero for missing usage or promoting a critic's taste to functional evidence.
- [Prysm's MatterBench](https://prysmfoundry.com/matterbench/) already names a [legal AI evaluation](https://legaltechnology.com/from-tasks-to-matters-new-benchmark-tests-the-limits-of-frontier-ai/). MatterBench by Atomontage evaluates interactive 3D creation. The two projects are unrelated.
