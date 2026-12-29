# Railway correction · 16 December 2026

**Zero of fifteen players descended on the tested route.** The original result was three of fifteen. The task calls for walkable entrances from the surface to the stations. The first grader checked if the player finished at least two metres below zero after twelve forward inputs. It never checked the starting height. We found this problem while inspecting the saved traces from the completed railway block, while other tasks were still running.

## What changed

All three false positives used Qwen2.5-Coder 0.5B with the assembly kit. Each player started and ended at the same coordinates. Positions are in metres, with Y measuring height.

| Run suffix | Seed | First and last (X, Y, Z) | Forward moves | Supported positions | Recorded → reviewed |
| --- | ---: | --- | ---: | ---: | --- |
| t0005 | 735 | (1, −6, 5) | 0 | 0 / 13 | Pass → Fail |
| t0010 | 731 | (12, −3, −1) | 0 | 13 / 13 | Pass → Fail |
| t0014 | 732 | (0, −6, −5) | 0 | 0 / 13 | Pass → Fail |

We replayed all fifteen paths, including the twelve originally graded as failures. Ten players never moved on this route. The other five moved horizontally on a level floor. No boarding, travel, exit or session outcome changed. The [primary beacon comparison](FIELD_PROTOCOL.md) does not involve this task. We did not change any prompt, replace any trial or send another model request.

## How to read the records

- The original experiment is `exp-f70bee3b63bc-001`. Its ZIP has SHA-256 `86977c8183f1e402b91aa13732af14fbf55a4bb4145a8b199a1b2c1bf549e5a4`. The ZIP, raw trial records, original field study exports and grouped JSON preserve the collected scores.
- The [historical gallery](ARCHIVE_RECHECK.md) keeps the original field observations. A complete field report requires the later replay data. In that report, the [trial, edit and check tables](../examples/COLUMNS.md) label changes alongside the originals. The field report builder writes `railway-review.json` and `railway-positions.csv` alongside the field study data. Use `reviewed_outcome` in the field check table and `reviewed_passed` in the field sessions. The 195 positions include the start and all twelve responses to input for every field trial.
- Starting and finishing positions were recorded at collection. The eleven intermediate positions and support observations for each run come from replay. The [review code](../matterbench/railway.py) matches the saved source bytes and both endpoints, recomputes the rule and checks every other verdict before publication.
- We designed the new rule after inspecting the data. A [regression case](../scripts/probe_controls.py) starts at the lower station on a valid floor. It fails the revised check. The intact route descends three metres and passes. The [previous 36 controls](history/probe-controls-v1.json) and [37 controls used in this review](history/probe-controls-v2.json) are separate from the model trials.

## Supported descent v2

The [revised probe](../matterbench/browser.py) requires a start less than 5 cm from surface height, support at all 13 measured positions, at least one move and a drop of 2 m or more from the starting height. A floor must be within 5 cm vertically with 1.5 cm horizontal tolerance. Each accepted move is 0.5 m forward along negative Z, with a vertical change below 30.5 cm. A blocked input can leave the position unchanged. The rule tests a specific route and can miss stairs elsewhere. It cannot certify the appearance of a station or whether a human could find the way.

The field runner remained frozen at `d2b3d8c`. A fresh controlled Three.js railway plan in the current runner records `descent_rule=supported-v2` and gets a different plan ID. The task text is unchanged. Use the original field runner package if you need to reconstruct the historical plan.

## Reproduce the difference

After the [standard setup](../REPRODUCIBILITY.md), run the following in a fresh source directory.

```sh
python scripts/fetch_examples.py
matterbench audit examples/exp-f70bee3b63bc-001.zip
```

The second command is expected to return status 1. Its audit lists the three differences. Check the full collection against the released recheck using a new output directory.

```sh
python scripts/recheck_examples.py --out exports/confirm --compare-release
```

This comparison returns success only when archive digests, snapshot identities, statuses, before and after decisions on edits, skipped cases, grade differences and recorded descent paths match the release. Host details and wall times can vary. The same team performed the recheck with the same renderer. Independent verification remains valuable.
