# Preparing real Lua and JavaScript from the same brief

**Parsing was a poor predictor of usable output.** A local Qwen2.5-Coder 1.5B model wrote nine Lua scripts and nine JavaScript modules for [Signal Rock](../tasks/signal.json). Five Lua scripts parsed. Inspection found empty callbacks, messages in place of behavior and one unconditional loop. All nine JavaScript modules parsed. Every one failed to initialize in the original browser setup. The errors implicated an unavailable add-on.

No Virtual Matter project was created. No Lua was executed. Only the JavaScript files had a browser test. The records support a comparison of source preparation under specific guides. The relative performance of the two platforms remains unknown.

[Paired experiment](../examples/exp-6fe88aefa036-001.zip) · [Lua guide experiment](../examples/exp-566dde7edbc3-001.zip) · [JavaScript guide experiment](../examples/exp-2caecb3b10a1-001.zip) · [Independent source checks](history/pilot-source-audits.json) · [All trial rows](../examples/trials.csv)

## First three pairs

The [initial protocol](SOURCE_PILOT.md) was committed at `0d34ab805ca7315dfd30e760df4d7e9ccac1f513`. Each row is a sampling seed. The same model received the same user request with different target-specific system instructions. These were one-shot generations with no domain toolkit. The benchmark runner recorded a Lua syntax rejection as a build error. Accepted files were marked blocked for execution.

| Seed | Lua 5.4.4 | JavaScript module in Node 22.22.3 | Separate browser observation |
|---|---|---|---|
| 401 | Rejected. Used a method-call colon on an assignment target. | Accepted | Bare package imports. The first unresolved module was the camera add-on. |
| 402 | Accepted. Returned a table, redefined the two flags as functions and printed messages. | Accepted | Tried to construct `THREE.OrbitControls` on the core namespace. |
| 403 | Accepted. Called an unconditional loop at load, with empty callback bodies. No returned behavior table. | Accepted | The same unavailable constructor. |

The only attempt at a voxel addition in these three Lua files was in the file that failed to parse. The loop in the third file prompted a [specific upload check](../matterbench/adapters.py) and [regression cases](../tests/test_source_checks.py). This is a conservative guard for a literal loop. It can flag a loop that contains an exit and miss other ways of hanging a session.

## Follow-up with new seeds

Before generating the next twelve files, we committed [two targeted guide changes](SOURCE_GUIDE_PILOT.md) at `a0cb1d2`. A shared seed is a pairing device. It cannot make two different prompts consume the same token draws. Each guide comparison used a separate six-job shuffle. In both, the resulting order placed all three new-guide jobs before all three baseline jobs. Duration and any temporal trend are confounded. The workstation was shared with other activity.

| Target and guide | Seeds | Parsed | Inputs per call | Outputs by seed | Median generation | Median trial |
|---|---|---:|---:|---|---:|---:|
| Lua original | 401–403 | 2/3 | 308 | 279, 193, 263 | 13.69 s | 14.71 s |
| JavaScript original | 401–403 | 3/3 | 210 | 673, 615, 303 | 26.85 s | 30.58 s |
| Lua original | 411–413 | 1/3 | 308 | 1,399, 145, 1,399 | 61.07 s | 62.10 s |
| Lua lifecycle | 411–413 | 2/3 | 380 | 151, 79, 170 | 10.44 s | 11.48 s |
| JavaScript original | 411–413 | 3/3 | 210 | 936, 616, 682 | 28.17 s | 32.19 s |
| JavaScript core | 411–413 | 3/3 | 252 | 346, 747, 296 | 15.69 s | 19.25 s |

Input and output values are llama.cpp prompt tokens and evaluation runs in ascending seed order. Generation covers the recorded local inference process. The trial also includes checking weights, parser setup and, for JavaScript, the browser. All 18 attempts completed within 180 seconds each. No price was assigned to CPU time. The matched samples are too small for a performance ranking. The [grouped measures](../examples/summary.json) omit success rates for source-only Lua.

### What changed in the Lua files

| Seed | Original | Lifecycle instructions |
|---|---|---|
| 411 | Unclosed code fence and repeated declarations at the output limit. No complete callbacks. | Parsed and returned a table with Start and Update. Assigned functions to the two flags despite the new warning. Called an undefined start method on that table. No voxel edit. |
| 412 | Parsed, declared both callbacks and redefined the flags as methods. Invoked a stub main function and omitted the table return. | Parsed and returned the table. Both callbacks contained only comments. |
| 413 | Unclosed code fence and truncated list of voxel additions at the output limit. | Tried to declare a method with `local function self:Start()`. Rejected by the parser. Used lookup calls in the body but authored no geometry. |

No explicit unconditional loop occurred in the follow-up. Neither accepted lifecycle revision built any geometry in its source. In the baseline, the truncated list was the only attempted series of voxel additions. These are source observations. No runtime oracle validated any engine call. A useful next test would compare a minimal executable callback template against the prose alone with a functioning, instrumented editor.

### What changed in the JavaScript files

All six programs attempted `new THREE.OrbitControls(...)`, even when the guide explicitly called out its absence. All six failed at that constructor and had two uniform white captures each. The new wording changed the output lengths and did not eliminate this error at any of the three fresh seeds. This led to the [camera add-on replay](CONTROLS_REPLAY.md), which changes library exposure while holding the nine original JavaScript files fixed.

## Check the records

The three experiments used the same worker image, recorded by digest. Each reviewed archive includes an inventory of file checksums. The recheck recorded compiler versions, reconstructed prompts, compared model replies with saved source, verified SHA-256 values and passed text on stdin to a parser with no network. All 18 agreed. Run this from the checkout after building the worker. The parser never imports the submitted program.

```sh
python scripts/check_syntax.py examples/exp-6fe88aefa036-001.zip examples/exp-566dde7edbc3-001.zip examples/exp-2caecb3b10a1-001.zip --log private/source-repeat.json
```

The regular `matterbench audit` command skips all practical JavaScript and all Virtual Matter source. The separate sensitivity replay is deliberately restricted to the reviewed example archives. Review [the isolation boundary](../SECURITY.md) before any untrusted work.
