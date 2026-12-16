# Local pilot protocol · incremental generation

This is a time-stamped internal plan for a follow-up pilot. It is not an externally registered study. Its design was informed by the earlier Signal Rock failures. It does not change those results.

## Questions

Can a tiny offline coding model use an edit interface to produce a working signal? Over a ten-request session, how many new requests can it satisfy, how many earlier verified behaviors survive, and how much source and geometry remain intact? Can an evaluator distinguish persistent irrelevant geometry from preserved behavior?

## Fixed allocation

- Three independent sessions per task. Controlled Three.js, `qwen-local`, CPU, prompts as released, edit workflow only. Use three seeds 191–193 for Signal Rock and 201–203 for the town. The task is fixed within each invocation. Repetition order is shuffled in advance. No extra sampling, replacements or manual repairs.
- Allow 120 seconds per smoke trial and 900 seconds per full town. Keep the 1,400-token output cap, temperature 0.45, pinned local weights and four CPU threads. One generation per turn, up to 12 edits. Keep the same evolving project. Only release the next prompt after saving the current snapshot.
- Record every allocation including terminal failures. Include all trials in the success denominator. Report completed turns, activity, applied edits, visible results, verified criteria, prior losses and unverified criteria. Never carry a grade forward just because source survived. Treat all turns of one project as dependent.
- No dollar inference, preference or editor advantage estimates. This pilot changes the action vocabulary, feedback history and available construction primitives. The original smoke tests use different seeds and a different harness revision. Any differences are exploratory. Structured generation alone cannot establish that the agent created each implemented feature.

```sh
matterbench run --task signal --environment threejs --model qwen-local --workflow edits --trials 3 --seed 191 --max-time 120
matterbench run --task evolving --environment threejs --model qwen-local --workflow edits --trials 3 --seed 201 --max-time 900
```

Read the [edit instructions](../matterbench/guides/edits.md), [decoder grammar](../matterbench/guides/edits.gbnf), [implementation](../matterbench/edits.py) and [technical routes](../matterbench/guides/routes.json) alongside the recorded model outputs.
