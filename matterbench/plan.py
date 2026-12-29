"""Factorial allocation with immutable, replayable job inputs."""

import itertools
import math
import random
import shlex
from . import VERSION
from .virtual_matter import REVISIONS
from .adapters import ENVS, WORKFLOWS, TRACKS, GUIDES, IMAGE, SYNTAX_IMAGE, guide
from .budget import ceiling
from .core import RUNS, catalog, command as tool_output, digest, ident, now, provenance, read, suite, write
from .offline import WEIGHTS, context_tokens, pinned
from .assembly import tool_digest


def csv(v):
    parts = [ident(s.strip()) for s in v.split(",")]
    if len(parts) != len(set(parts)):
        raise ValueError("Duplicate factor level")
    return parts


def technical_guide(env, track, workflow, level):
    text = guide(env, track, workflow)
    key = env + "/" + workflow if workflow in ("edits", "assembly") else env
    if level == "base":
        return key, text
    variants = read(GUIDES / "variants.json")
    variant = variants.get(level)
    if not variant or (env, track, workflow) != (
        variant["environment"],
        variant["track"],
        variant["workflow"],
    ):
        raise ValueError(f"Unknown or incompatible documentation variant {level}")
    old, new = variant["find"], variant["replacement"]
    if not old or old == new or text.count(old) != 1:
        raise ValueError("The documentation change no longer matches a single source passage")
    return key + "/" + workflow + "/" + level, text.replace(old, new)


def plan(a):
    s = suite(a.suite) if a.suite else None
    tasks = catalog()
    selected = {k: tasks[k] for k in (s["tasks"] if s else [a.task])}
    if "farm" in selected and a.track == "controlled" and not a.dry_run:
        raise ValueError(
            "Litterbox Two requires independent animal behavior and audio. "
            "The controlled kit has neither. Use --track practical with a source model."
        )
    models = read(a.models_file)
    providers = {k: models[k] for k in csv(a.model)}
    for rule in providers.values():
        allowed = {
            "provider",
            "model",
            "usage",
            "max_input",
            "max_output",
            "pricing_date",
            "sha256",
            "temperature",
            "usd_per_million",
        }
        if isinstance(rule.get("usd_per_million"), dict) and set(rule["usd_per_million"]) - {
            "input",
            "output",
            "cached",
        }:
            raise ValueError("Unexpected rate fields")
        if set(rule) - allowed or rule["provider"] not in ("openai", "anthropic", "local", "llama.cpp"):
            raise ValueError("Unknown model field or provider. Never put secrets in model configuration.")
        if rule["provider"] in ("openai", "anthropic") and not a.dry_run:
            ceiling(rule)
            if not (a.allow_paid and a.max_cost and a.experiment_cost):
                raise ValueError(
                    "Paid mode requires --allow-paid and positive --max-cost and --experiment-cost"
                )
    envs = csv(a.environment)
    iteration = getattr(a, "iteration", None)
    if iteration is not None and (
        envs != ["virtualmatter"] or iteration not in REVISIONS or a.track != "practical"
    ):
        raise ValueError("A platform is a pinned Virtual Matter iteration")
    flows = csv(a.workflow)
    docs = csv(a.documentation)
    if set(envs) - set(ENVS) or set(flows) - set(WORKFLOWS) or a.track not in TRACKS:
        raise ValueError("Invalid environment, track or workflow")
    if not 1 <= a.trials <= 10000:
        raise ValueError("trials must be 1..10000")
    for v in [a.max_cost, a.max_time, a.experiment_cost]:
        if v is not None and (v < 0 or not math.isfinite(v)):
            raise ValueError("Budgets must be nonnegative and finite")
    if a.max_time == 0:
        raise ValueError("max-time must be positive")
    offline = any(r["provider"] == "llama.cpp" for r in providers.values())
    device = getattr(a, "local_device", None)
    if device and not all(r["provider"] == "llama.cpp" for r in providers.values()):
        raise ValueError("--local-device is only available for pinned llama.cpp experiments")
    if a.local_context is not None and not all(r["provider"] == "llama.cpp" for r in providers.values()):
        raise ValueError("--local-context is only available for pinned llama.cpp experiments")
    if a.vm_source_only and (
        "virtualmatter" not in envs
        or a.track != "practical"
        or a.vm_test
        or a.allow_paid
        or any(r["provider"] != "llama.cpp" for r in providers.values())
        or any(len(t["turns"]) != 1 for t in selected.values())
        or flows != ["direct"]
    ):
        raise ValueError(
            "--vm-source-only requires a one-turn practical task, Virtual Matter, direct workflow "
            "and pinned local models. Paid or live execution is incompatible."
        )
    if {"structured", "edits", "assembly"}.intersection(flows) and (
        a.track != "controlled"
        or envs != ["threejs"]
        or any(r["provider"] != "llama.cpp" for r in providers.values())
    ):
        raise ValueError(
            "Structured and edit decoding require controlled Three.js with a pinned local model"
        )
    if offline and "visual" in flows:
        raise ValueError("Offline models are text only")
    for alias, rule in providers.items():
        if rule["provider"] == "llama.cpp" and not pinned(alias, rule):
            raise ValueError("Only the pinned local weights and generation parameters are supported")
    for task in selected.values():
        if task["assets"] == "assisted" and not a.dry_run:
            raise ValueError("Asset-assisted tasks require a registered asset adapter")
    host = provenance()
    if iteration is not None:
        host.pop("three", None)
    parser_image = None
    inspect_image = ["docker", "image", "inspect", "--format", "{{.Id}}"]
    if iteration is not None and a.vm_source_only:
        # Native source checks need only the parser. Keep full-worker installations usable.
        parser_image = SYNTAX_IMAGE
        image_id = tool_output([*inspect_image, parser_image])
        if not image_id and (full := tool_output([*inspect_image, IMAGE])):
            parser_image, image_id = IMAGE, full
        host["worker_image_id"] = image_id
    elif a.track == "practical" and ("threejs" in envs or a.vm_source_only):
        host["worker_image_id"] = tool_output([*inspect_image, IMAGE])
    if offline:
        host["llama_cpp"] = (
            tool_output(["llama-completion", "--version"], include_stderr=True) or "unavailable"
        ).splitlines()[-2:]
        if device == "metal":
            host["llama_devices"] = tool_output(["llama-completion", "--list-devices"], include_stderr=True)
    jobs = []
    instructions = {}
    for tid, env, model, flow, doc, rep in itertools.product(
        selected, envs, providers, flows, docs, range(1, a.trials + 1)
    ):
        t = tasks[tid]
        key, technical = technical_guide(env, a.track, flow, doc)
        if iteration is not None:
            technical = technical.replace(
                "Target iteration076 or later.", f"Target Virtual Matter release/iteration{iteration:03}."
            )
        instructions[key] = technical
        grammar = {"structured": "world.gbnf", "edits": "edits.gbnf", "assembly": "assembly.gbnf"}.get(flow)
        local = providers[model]["provider"] == "local"
        jobs.append(
            {
                "task": tid,
                "task_version": t["version"],
                "task_sha256": digest(t),
                **(
                    {"descent_rule": "supported-v2"}
                    if tid == "railway" and env == "threejs" and a.track == "controlled"
                    else {}
                ),
                **(
                    {"join_rule": "reciprocal-v2"}
                    if tid in {"evolving", "treasure"} and env == "threejs" and a.track == "controlled"
                    else {}
                ),
                "model": model,
                "model_config": providers[model],
                "agent": "fixture" if local else "source-agent-v1",
                "harness": VERSION,
                "environment": env,
                **(
                    {"iteration": iteration, "engine_revision": REVISIONS[iteration]}
                    if iteration is not None
                    else {}
                ),
                "track": a.track,
                "assets": t["assets"],
                "domain": t["domain"],
                "workflow": flow,
                "workflow_version": "1",
                "grammar_sha256": digest((GUIDES / grammar).read_bytes()) if grammar else None,
                **(
                    {"guide_key": key, "toolkit_sha256": tool_digest(flow)}
                    if flow in ("edits", "assembly")
                    else {}
                ),
                "variant": ident(a.variant),
                "repetition": rep,
                "sample_seed": (a.seed + rep - 1) % (2**31),
                "toolset": (["edit_scene"] if flow in ("edits", "assembly") else [])
                + [
                    "write_source",
                    "parse_lua" if env == "virtualmatter" and a.vm_source_only else "render_and_observe",
                ]
                + (["revise_once"] if flow in ("repair", "visual") else []),
                "documentation": digest(instructions[key]),
                **({"documentation_variant": doc, "guide_key": key} if docs != ["base"] else {}),
                "sdk": host["three"] if env == "threejs" else "unverified",
                "cli": host["cli"] if env == "virtualmatter" else None,
                "seconds": a.max_time if a.max_time is not None else t["budget"]["seconds"],
                "max_cost": min(a.max_cost, t["budget"]["usd"])
                if a.max_cost is not None
                else t["budget"]["usd"],
                "vm_test": a.vm_test and env == "virtualmatter",
                **({"vm_source_only": True} if env == "virtualmatter" and a.vm_source_only else {}),
                **({"parser_image": parser_image} if parser_image else {}),
                **({"local_device": device} if device else {}),
            }
        )
        if providers[model]["provider"] == "llama.cpp" and (
            a.local_context is not None or "context_cap" in WEIGHTS[model]
        ):
            if a.local_context is not None:
                jobs[-1]["local_context"] = a.local_context
            jobs[-1]["local_context"] = context_tokens(jobs[-1])
    random.Random(a.seed).shuffle(jobs)
    command = [
        "matterbench",
        "compare" if a.command == "compare" else "run",
        "--suite" if s else "--task",
        a.suite or a.task,
        "--environment",
        a.environment,
        "--model",
        a.model,
        "--workflow",
        a.workflow,
        "--trials",
        str(a.trials),
        "--seed",
        str(a.seed),
        "--track",
        a.track,
        "--variant",
        a.variant,
    ]
    for k in ("max_time", "max_cost", "experiment_cost", "local_context"):
        if (v := getattr(a, k)) is not None:
            command += ["--" + k.replace("_", "-"), str(v)]
    if iteration is not None:
        command += ["--iteration", str(iteration)]
    if device:
        command += ["--local-device", device]
    if docs != ["base"]:
        command += ["--documentation", a.documentation]
    if a.models_file != "models.json":
        command += ["--models-file", "reproduction-models.json"]
    if a.allow_paid:
        command += ["--allow-paid"]
    if a.vm_test:
        command += ["--vm-test"]
    if a.vm_source_only:
        command += ["--vm-source-only"]
    routes = read(GUIDES / "routes.json") if a.track == "controlled" else {}
    p = {
        "schema": 1,
        "version": VERSION,
        "seed": a.seed,
        "suite": s,
        "tasks": selected,
        "rules": providers,
        "instructions": instructions,
        "routes": {k: routes.get(k, []) for k in selected},
        "experiment_cost": a.experiment_cost or 0,
        "jobs": jobs,
        "command": shlex.join(command),
    }
    p["plan_id"] = "exp-" + digest(p)[:12]
    p["host"] = host
    return p


def allocate(p):
    for i in itertools.count(1):
        name = p["plan_id"] + f"-{i:03}"
        root = RUNS / name
        try:
            root.mkdir(mode=0o700, parents=True, exist_ok=False)
        except FileExistsError:
            continue
        p.update(id=name, started=now())
        for j, c in enumerate(p["jobs"]):
            c["run"] = f"{name}-t{j + 1:04}"
        write(root / "manifest.json", p)
        write(root / "reproduction-models.json", p["rules"])
        return root
