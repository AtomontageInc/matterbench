# Phase 2

We compare what one coding agent builds in two environments. The model, user-facing assignment and time limit stay the same. The language, tooling, libraries and runtime change together. A paired difference cannot identify which one caused the outcome. The sponsor makes Virtual Matter.

## Check the evidence in a minute

From a clean Git clone with Python 3.12, run the following command at the repository root.

```sh
python3 -I phase2/verify.py
```

The verifier uses the standard library and no network. It compares all 13 registered files to their frozen SHA-256 values, checks the creative prompts and task order, reads every listed calibration artifact and validates each member of both generated source archives. It independently recomputes rotation and stair support from the recorded observations.

| Lighthouse C01 | Virtual Matter | Three.js |
|---|---:|---:|
| Creator wall time | 29m 32s | 29m 36s |
| Returned output tokens | 47,381 | 55,448 |
| Measured angular speed | 21.20°/s | 24.06°/s |
| Stair samples with support within 30 cm | 48 of 48 | 48 of 48 |

[Play Eider Light](https://play.virtualmatter.ai/p/matterbench-lighthouse-c01-g9wl86y5) · [Play Vesper Light](https://bench.virtualmatter.ai/generated/vesper-light/) · [Compare six views and inspect failures](https://bench.virtualmatter.ai/phase2/calibration/)

The hosted test applied movement inputs to an independent walker using the submitted Lua movement code. We separately opened the game as a guest. The browser test drove a continuous keyboard route. Its first attempt missed a turn and one geometry test encountered a billboard. The inspection used the same saved build throughout. The verifier reports the height change from spawn to the gallery, which includes the approach as well as the climb. These checks do not determine artistic preference or test every possible route.

## Inspect or reproduce

| Location | Purpose |
|---|---|
| [registration/PROTOCOL.md](registration/PROTOCOL.md) | Population, exposure rules, endpoints, failure handling and uncertainty |
| [registration/protocol.json](registration/protocol.json) | Machine-readable briefs, criteria, conditions and file hashes |
| [registration/RUNNING.md](registration/RUNNING.md) | Live execution with your own subscription, editor and isolated workspace |
| [calibration/brief.txt](calibration/brief.txt) | Byte-identical task wording supplied to each creator |
| [calibration/vm](calibration/vm) and [calibration/three](calibration/three) | Source ZIPs, exact prompts, ledgers, direct captures and route files |
| [calibration/inspection.zip](calibration/inspection.zip) | Original runtime observation code for these specific creations |
| [calibration/audit.csv](calibration/audit.csv) | Deterministic action sample with a review of mixed categories |

The calibration preceded the [public registration](https://bench.virtualmatter.ai/phase2/protocol/). Its two sessions are excluded from the scored study. The scored study comprises three independent attempts per environment for each of the Lighthouse, Fishing Village and Evolving World. A town stays in one conversation through ten requests, with nine changes after initial creation.

For a new paired run, change into `phase2/registration` and follow the setup instructions there. The launcher checks the original versions and requires the original hosted revision. A different toolchain belongs in a separately named condition. The stored agent code expects the macOS execution environment described in the guide. Review generated work before execution and use your own resources. No platform access, deployment or AI provider credentials are embedded.

## Independent challenges

Check whether the routes really cross the doorway. Reproduce the ray measurements with an independent inspector. Look for an error in category assignments or a missing control on the conventional web side. Report both successes and failures with the exact source hashes, commands and input traces. Include a small sanitized evidence set and the conditions needed for someone else to reproduce it. See [the contribution guide](../CONTRIBUTING.md).
