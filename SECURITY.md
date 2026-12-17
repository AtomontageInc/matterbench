# Security and release checklist

Treat model output, candidate programs, ZIP submissions, images, error text and browser content as untrusted. Use a disposable machine or VM for third-party work. Never execute commands copied from a report without inspection. A SHA-256 inventory detects changed bytes. Anyone who changes the files can recalculate it. Establish provenance separately.

## Boundaries

| Component | Protection | Remaining exposure |
|---|---|---|
| Agent | Text and optional screenshots only. No shell, tool server, browser or access to the evaluator. One complete source response at a time. | Paid providers receive the selected inputs. Keep confidential briefs, sources and images out of remote trials. Prompts can influence subsequent turns. |
| Controlled web worker | Only finite, bounded scene data is accepted. A trusted renderer consumes it. Separate process, fresh Chromium profile, sandbox on native hosts, intercepted requests, blocked service workers, deadline. | WebGL, image decoders, drivers and browser libraries remain dependencies. Use current system security updates. Resource consumption depends on geometry. |
| Practical web worker | A new Docker container reads the module on stdin. No bind mounts, host environment, daemon socket, public network, Linux capabilities or persisted browser state. Non-root user, read-only root, capped memory, CPU, PID count and temporary storage. | The worker uses Chromium without its inner sandbox in Docker. A container shares a kernel. Use a separate machine for hostile submissions. Treat its output as diagnostic. No raw module contributes automatic behavioral passes. |
| Virtual Matter | Hosted generation requires an operator-designated test service, isolated profile, specific opt-in and one new editor. Uncertain execution is terminal. Server code runs inside that service. | A hostname alone cannot prove tenancy. Confirm isolation, billing, token scope, compatible builds and disposal with the operator first. Editors may persist. Never give these scripts production rights. |
| Costs | Reserve the worst-case configured request before dispatch. Include failed calls in both caps. Stop future calls after uncertain usage. | A misconfigured token ceiling, model alias or price can cause an underestimate. Use a provider-side hard limit. External infrastructure needs separate approval and metering. |
| Evidence | Private directories are ignored. Generated files have restrictive permissions. Exports reconstruct a bounded selection, avoid symlinks, omit mirror metadata, redact patterns and require affirmative media review for non-controls. | Arbitrary names, pixels, proprietary styles, embedded strings and unusual credentials require manual inspection. A local grader cannot authenticate the original runtime or the submitter. |

## Local replay

`matterbench replay` listens on IPv4 loopback only. Keep the printed URL private. Each invocation creates a new random path and serves just the installed player and a verified data file. Shared sessions check Host and Origin and bound each message to 32 KiB. Peers can still misrepresent their state. There is no account authentication, authoritative server or persistent save. The remaining participant supplies current progress on rejoin. Stop the process when finished. Do not proxy it to a public interface. The replay has no scoring authority.

## Storage and isolation

Start with ample free storage on the host and Docker data volumes. Check `df -h .` and `docker system df` and the Docker Desktop storage settings. The optional helper `python scripts/build_worker.py` requires 6 GiB free on the checkout volume before starting. During the build it also checks free space once per second and stops the build client below 3 GiB. It runs a bounded WebGL test on the result. The checks cannot detect a separate Docker volume filling up or guarantee that the daemon stops immediately. Build layers, export, unpacking and the Linux VM can consume space simultaneously. A local build reached the image export step with about 2 GiB initially free and failed with a storage I/O error. Do not retry on a low-space machine. A Docker Desktop restart interrupts other containers. Never use global cleanup to remove benchmark data.

The native, locked environment runs the full controlled suite without Docker. The default CLI does not start containers. Only use a trusted locally built worker image. The practical adapter uses `--pull=never`. Its image tag is not a signature. The Docker context uses an allowlist. Do not pass keys as build arguments or mount credentials.

## Contributions and hosted services

Use your own credentials and compute for optional experiments. Keep input keys in a local environment or secret manager. Never send them to a maintainer or an agent in a prompt. Model access, an optional disposable editor and website deployment are separate trust boundaries. Keys for one do not belong in another.

Fork contributions must be testable with public dependencies and local fakes. The repository workflow uses GitHub-hosted runners, read-only repository access, no persisted checkout token and no model, editor or deployment credentials. Keep fork code in an unprivileged context. Never run a PR on a production host or load secrets, caches or credential-bearing artifacts from another job. Inspect changes to build scripts, dependency locks, Dockerfiles, workflow files and generated data before running them. The repository contains no job that publishes the site. Deployment uses a separately reviewed release.

Report a suspected secret or a security defect privately to a maintainer. On GitHub use **Security → Report a vulnerability** if available. If unavailable, request private contact without publishing sensitive details. Include a safe reproducer, affected revision and impact. Never include a live key or personal data in a public issue or PR.

## Historical dependency pins

Use the current `pyproject.toml`, `uv.lock` and `package-lock.json` for new work. Check `uv audit --frozen` and `npm audit --ignore-scripts` before a release. The original sampling archives preserve their old manifests for forensic comparison. The old Pillow and pytest pins have published advisories. Use `python scripts/prepare_replication.py field --out exports/field-runner` for a fresh run with updated Python dependencies. See [the reproduction guide](REPRODUCIBILITY.md#repeat-a-fixed-design). Keep any unavoidable historical execution isolated from accounts, the network and untrusted inputs.

## Before sharing

1. Keep `runs/`, `private/`, `.cache/`, `ballots/`, `exports/`, mirrors, model weights, provider settings, screenshots and logs private by default. Never point a file server at the checkout root. The static server example serves only `site/` on loopback.
2. Use non-sensitive tasks. Set `MB_REDACT` to additional literal terms separated by `|`. Standard filters cover known key patterns, email, personal paths, private address ranges, token-like fields, URL strings and the configured provider keys. Filtering can change a prompt or make source unavailable. No claim of exhaustive detection.
3. Build a restricted export. Inspect every field, including errors, tool results and configuration. Before adding `--reviewed`, inspect all attempts, raw model responses, visual inputs and output pixels. Review project documentation, local brand settings, licenses and tracked source separately. The source download comes from the current Git commit. Generated HTML, JSON and downloadable ZIPs all need review.
4. Verify the archive and independently regrade eligible snapshots. Check the complete allocation, including failures. Do not execute code from a downloaded archive or replace local test files with submitted ones. The `site --examples` path is for repository-curated records only. Use `verify` and `audit` for independent inspection of submissions in isolation.
5. Seek explicit release and distribution approval before sending, publishing, deploying or granting access. Host static output on a separate origin without cookies or ambient credentials. Keep the content security policy in the generated pages. Never put a ballot key in a shared folder.

If a secret appears, stop distribution, revoke it through the owner, quarantine the affected records and inspect history and derived downloads before regenerating. Report defects privately to the repository maintainers with a synthetic reproducer. Omit real tokens, private URLs and user data.

## Source preparation and replay

Untrusted local Lua source preparation uses a non-executing Lua 5.4 parser inside the offline worker. The opt-in hosted path includes a separate narrow pre-upload check. It rejects a binary prefix and the literal `while true do` pattern observed in a model output. It does not prove termination, bound server resources, validate engine calls or guarantee safety. The check happens before script upload. Editor creation may already have occurred. A nonproduction environment with quotas, a kill switch and disposal procedures is still necessary.

The default ZIP audit never runs raw submitted JavaScript. The separate `scripts/controls_replay.py` command intentionally runs the nine reviewed files in fresh isolated workers. It copies and hashes two fixed example archives before extraction, verifies the source digests and refuses different bytes. It cannot be pointed at an arbitrary submission. HTML source previews are inert escaped text. Only the trusted viewer can play validated data-only worlds in the static gallery.
