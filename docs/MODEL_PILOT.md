# Matched local model pilot

## Design

After the first 0.5B model copied the worked example in three signal trials, the next engineering question is whether another model in the same family can deliver more behavior through the same edit kit. This study uses the no-example guide to reduce copying of the two unrelated demonstration commands. It uses new seeds, separate from the [documentation test](GUIDE_PILOT.md). This protocol was written before observing either follow-up. It is an exploratory local plan with no external registration.

Allocate a two-model block for each seed 301, 302 and 303, then shuffle the six jobs. Use the same Signal Rock specification, controlled Three.js observer, no-example guide, action grammar, single edit batch, 120-second limit, CPU-only execution, four threads, temperature 0.45, context of 8,192 and 1,400 output-token limit. No repairs, replacement trials, model APIs or adjudicated visual ratings. Record all outcomes.

Compare both Q4_K_M quantizations, the [0.5B weights](https://huggingface.co/Qwen/Qwen2.5-Coder-0.5B-Instruct-GGUF/tree/ebb2015119c907b064c512bf053e945850b5875f) and [1.5B weights](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF/tree/f86cb2c1fa58255f8052cc32aeede1b7482d4361). The pin and model digest are separate for each. The same integer seed does not imply the same token draws across models.

```sh
python scripts/fetch_model.py qwen-local
python scripts/fetch_model.py qwen-1.5b
matterbench compare --task signal --environment threejs --models qwen-local,qwen-1.5b --workflow edits --documentation no-example --trials 3 --seed 301 --max-time 120
```

Count complete objective successes, individual walk / rotation / switch passes, build and render rates, all-trial median seconds, unavailable usage and timeout frequency. Keep partial functionality visible. Similar outcomes on three seeds cannot establish equivalence. Different training data, model behavior and quantization effects prevent attribution solely to parameter count. Hardware contention and caching can affect latency.
