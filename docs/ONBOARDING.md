# Virtual Matter onboarding audit

Inspection date 2026-12-16. The developer page, public guide, npm metadata, installed help, CLI handlers and available SDK references were read. Authentication was checked without retaining the identity. No world was started. No private source is required to reproduce the local benchmark.

## What a new agent can discover

| Interface | Observed contract | Boundary |
|---|---|---|
| [Developer entry](https://virtualmatter.ai/developers) | Start with the CLI from a coding harness. Device authentication is separate from the website agent and its credits. | A personal session can hide the sign-in step. The fresh benchmark home deliberately has none. |
| [CLI package](https://www.npmjs.com/package/virtualmatter) | Node 20+ for the inspected CLI. The local executable reported 0.6.8. npm reported 0.10.0. | Pin the executable. Do not mix latest docs and unrecorded versions. |
| New editor and mirror | `virtualmatter make NAME DIR --json` returns project and editor metadata. A mirror includes hidden connection state. `pull` addresses an existing editor. | MatterBench only creates a new editor in explicitly enabled test mode. Never submit the mirror. No hosted session was created in this audit. |
| File transfer | `sync` watches and transfers both ways. `push World.lua --json` transfers a named change, and `fetch` retrieves remote edits. | The inspected CLI supports a reload check through `atomo -- errors --after-reload World.lua`. An acknowledged file alone does not establish a hot reload. Avoid force, watch daemons and editor reuse in trials. |
| [SDK Lua](https://virtualmatter.ai/AGENTS.md) | Lua 5.4 behaviors return a table. Server voxel operations commit asynchronously. Persistent scripts use a LuaFile Asset on iteration076+. | Earlier path-based attachment can fail. The reference control passes a local parser only. It has no complete player controller. |
| Inspection | `run-lua --code 'return AE:GetVersion()'` and `errors` expose engine responses. The inspected `atomo` wrapper distinguishes Lua errors and unknown outcomes. | Some responses contain a JSON string inside JSON. Exit 3 is ambiguous. Never automatically resubmit. An empty error buffer can also follow a restart. |
| Capture | `screenshot --at x,y,z --rot yaw,pitch,roll --out frame.png`; client capture additionally requires a connected client. | An editor overview cannot verify the guest HUD, latency, collision or service availability. |
| MCP | `virtualmatter mcp` offers a stdio server with world, file, Lua, error and capture tools. The public page also describes an OAuth endpoint for integrations. | An empty-profile stdio handshake with CLI 0.6.8 returned 20 tools. Only initialization and listing were exercised. This harness uses named CLI operations. No conversation upload or secondary agent. |
| Replication | A session has an authoritative server. Synced scripts and voxel data, replicated properties, client-side input and RPCs are separate mechanisms. | Joining is insufficient evidence of synchronized state. No live guest clients were tested. |
| Publication | `status --json` inspects play servers. `publish` updates them. Visibility and new guest access require separate checks. An embed also needs COOP/COEP response headers. | No publish call in the adapter. No assumed public link or public uptime. |

The operating assumption is that a **non-production tenant is externally provisioned**. Ordinary personal credentials are enough for the platform's documented onboarding path, but do not designate an account as a disposable benchmark service. This runner recognizes the API base and isolated configuration directory overrides of the inspected CLI. Operators must verify that a chosen CLI honors them before use. Availability to outside contributors has not been established. A public account is unnecessary for the smoke suite.

## Clean-profile CLI checks

```sh
python scripts/vm_contracts.py
python scripts/cleanroom_vm.py --simulate-services --log private/clean-vm.json
```

The [distribution inspection](vm-contracts.json) fetched two public npm tarballs and pinned their SHA-512 digests. Both contained the commands, mirror identifiers, reload handler and environment overrides used by this adapter. Static matches do not establish behavioral compatibility. The [clean installations](cleanroom-vm.json) used separate temporary directories, empty profiles and fresh package caches. Both installed and answered help for nine commands. A stdio initialize and tools/list handshake advertised 20 tools on 0.6.8 and 30 on 0.10.0. The additions included asset operations and server management. An advertised operation may still require privileges. No tool was invoked, no new account authenticated and no world opened. An agent experiment must record the available inventory and restrict actual access to an explicit list.

### A failure caught with the real CLI

The initial Python integration double returned plain JSON for `make --json`. The installed 0.6.8 CLI also wrote two progress lines to stdout when mirroring files. Against synthetic services the first adapter raised a JSON parsing error after the simulated project was created. Retrying blindly at this point could leave an extra hosted project. The parser now accepts either a standalone object or the recognized progress preamble and one object. It compares identifiers and rejects malformed or ambiguous output. A [regression test](../tests/test_vm.py) preserves that case. The runner also sets `VIRTUALMATTER_NO_AUTO_LOGIN=1` to avoid an implicit sign-in.

The optional test runs each integrity-checked CLI against [in-memory service replies](../scripts/vm_fixture.mjs). No live editor, real access token or engine is involved. Both packages completed 20 commands each. The check covered one synthetic mirror, version parsing, a single upload and readback, confirmed reload, repeated unchanged pushes, three camera positions, an engine error buffer, a Lua error and a terminal unknown response. Screenshot bytes are a test pattern. These are command and serialization tests only. Details are in [the recorded installation results](cleanroom-vm.json).

## Recommended improvements and tests

| Priority | Product change | Repeatable outcome to measure |
|---|---|---|
| 0 | Guarantee a single versioned JSON object on stdout for `--json`. Route progress to stderr and return a durable creation receipt on partial failures. | Parse every command with a strict JSON decoder under ordinary creation, cold start, mirror failure and retry. Count duplicate projects. |
| 1 | Offer expiring test editors, narrowly scoped test tokens, a dry-run API and a documented teardown command. Include an explicit tenant identity in machine-readable status. | Fraction of fresh agents creating and retiring one isolated editor without assistance, plus leaked editor count. |
| 2 | Expose a single JSON capability manifest with engine build, template digest, CLI compatibility, Lua attachment mode, SDK/documentation revisions and supported MCP operations. | Version-selection mistakes and minutes until first loaded script across engine tracks. |
| 3 | Provide a documented deploy barrier returning asset availability, script start, last applied revision, voxel commit and fresh error cursor. Include idempotency keys and operation status. | Rate of duplicate edits, stale screenshots, ambiguous timeouts and hot-reload failures after 100 successive changes. |
| 4 | Provide a small versioned guest controller and a read-only observation and input replay API. Document logical clock, camera intrinsics and two independent test accounts. | Reproducible walk, train, shared counter and restart evidence across 3 fresh sessions per build. |
| 5 | Publish separate examples for editor URL, publication, share permission and guest readiness, with redaction-safe usage metering. | Time to first unauthenticated play and fraction of successful edits invisible to a new guest. |
| 6 | Test a documented geometry starter, with stairs, clearances, relative bounds and batched edits. | Change in first-attempt accessible interiors and retained routes at equal inference ceilings. |

See [discovery](../FINDINGS.md) for broader references and [adapter contracts](../ADAPTERS.md) for what is exercised.

## Evidence from model-written source

A [small offline test](SOURCE_RESULTS.md) produced nine Lua files for one signal task. Five parsed, including an unconditional loop and a script with empty callbacks. Two of three lifecycle-guide attempts parsed, versus one on the three matched baseline seeds. This result is limited to one local model, short benchmark-authored prompts and no editor. It cannot rate the entire public developer experience.

**Try a runnable, versioned starter.** Show an intentionally tiny server edit, a separate client input path, the order of callbacks and an idempotent hot reload. Include a negative example of a manual main loop and a concrete compiler diagnostic for invalid method syntax. Test the starter against the prose alone with previously unused seeds. Measure table return, valid callbacks, time to the first visible edit, repeated-edit idempotency and externally observed key response. Reveal the supplied functionality separately from what the agent created.
