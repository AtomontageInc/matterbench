# Offline gallery and source checks

23 December 2026 · [Archive inventory](../examples/SHA256SUMS) · [Parser results](source-audits.json) · [Original pilot audit](history/pilot-source-audits.json)

The local checkout contains 29 historical archives. The [before-and-after replay](../examples/transitions.json) covers the earlier 15 archives only. The 14 [field blocks](field-plan.json) added in `1edb20f` contain 145 additional trials. Requiring every archive to appear in the earlier replay prevented a local gallery build.

The gallery verifies the full archive inventory and the field allocation against its registered plan. The 45 recorded transitions stay with their original trials. Field trials display their original observations. A field summary requiring paired replays stays unavailable in this edition. The original, Chromium-only browser probe from `a84f1df` is stored as data in `docs/history/probe-browser.py.txt`. Its bytes match the [39 authored controls](probe-controls.json). The active browser probe also permits explicitly selected browsers for separate replays. The historical control grades are unchanged.

## Syntax replay

The practical task tables cover four experiments and 28 model files. The earlier parser audit covered the first three experiments and 18 files. We rechecked all four in a new local image with Node 22.22.3 and Lua 5.4.4. A valid program that would throw an error if executed and a truncated function declaration served as positive and negative controls for each parser. Both accepted the valid source and rejected the truncated source.

| Group | JavaScript parsed | Lua parsed | Reproduced observations |
| --- | ---: | ---: | ---: |
| Three pilot archives | 9/9 | 5/9 | 18/18 |
| Field archive `exp-e8f1aafa93a5-001` | 1/5 | 4/5 | 10/10 |

The four rejected field JavaScript modules ended unexpectedly. One Lua file started with a backtick. Every compiler version, outcome, source hash, environment, seed and recorded request agreed with the archived evidence. The 18 pilot records differed from the prior audit only in the identity of the worker used for the replay.

The worker received source text on standard input and parsed it with `node --input-type=module --check -` or `luac5.4 -p -`. Each check used a fresh non-root, read-only Docker container with no network or host volumes. The parser image has no browser. No submitted program ran. A successful parse cannot establish that the scene opened or any action worked.

## Reproduce

Use the [normal Python installation](../README.md) and Docker. Only the image build needs network access. The audit requires all 29 ZIPs from this checkout. Keep the output separate from the archived reports. A new build may have a different image identifier.

```sh
python -IB scripts/fetch_examples.py --check
docker build -f Dockerfile.syntax -t matterbench-syntax:0.1.0 .
python -IB scripts/check_syntax.py --parser-only --release --log private/source-recheck.json
matterbench site --examples --out site-examples
python scripts/check_site.py site-examples
python scripts/check_play.py site-examples
python scripts/check_touch.py site-examples
```

The [source input and output hashes](source-audits.json) identify each file and original worker. The parser report has SHA-256 `26b203060632ecac63db42223c0e087d1ea4b324bef8f9e220440c2d4c29b8d2`. The [worker entry point](../matterbench/raw.py) has SHA-256 `39f3f8070e09e457912a82c42d008ee71f5e3624fcedadbac00dfdc7f4500c72`. The historical ZIPs and the gallery are excluded from the new comparison site.
