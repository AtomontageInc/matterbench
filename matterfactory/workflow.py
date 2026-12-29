"""Evidence-aware selection without sending results or reviewer notes to a creator."""

from collections import defaultdict
import json
from pathlib import Path
import re
import sys

from . import VERSION
from .design import HERE, digest, need, encode
from .studio import SERVER, REVISION, CLIENT

SOURCES = {
    "models": "vm.models/1",
    "effort": "vm.effort/1",
    "worlds": "vm.worlds/1",
    "farm": "farm/1",
    "cutaway": "cutaway/2",
    "iterations": "vm.iterations/2",
    "study": "hinge.public/2",
    "props": "props/2",
    "fable": "vm.fable/1",
    "nemo": "vm.nemo/1",
    "context": "vm.context/1",
}
HOSTED = ("gpt-6.3-astra", "Codex CLI 0.178.0")
DATA = HERE.parent / "website/bench/data"
if not DATA.is_dir():
    DATA = Path(sys.prefix) / "share/matterfactory/evidence"


def votes(cut):
    """Same conservative two-judge rule. This is separate from functional validation."""
    decisions = defaultdict(list)
    result = {
        name: {side: dict(win=0, tie=0, loss=0) for side in ("outside", "inside")}
        for name in cut["models"].values()
    }
    for pair in cut["panel"]:
        for side in ("outside", "inside"):
            x, y = pair["X"], pair["Y"]
            vote = pair[side]
            decisions[pair["prop"], tuple(sorted((x, y))), side, pair["judge"]].append(
                pair[vote] if vote in ("X", "Y") else None
            )
    consensus = defaultdict(set)
    for (prop, models, side, _), choices in decisions.items():
        bucket = consensus[prop, models, side]
        if len(choices) == 2 and choices[0] and choices[0] == choices[1]:
            bucket.add(choices[0])
    for (_, models, side), winners in consensus.items():
        for m in models:
            bucket = "tie" if len(winners) != 1 else "win" if m in winners else "loss"
            result[cut["models"][m]][side][bucket] += 1
    return {k: v for k, v in result.items() if sum(v["outside"].values())}


def release(version):
    need(re.fullmatch(r"\d+\.\d+\.\d+", version), "Unexpected Virtual Matter version")
    return tuple(map(int, version.split(".")))


def leaderboard(data):
    """Keep distinct engine builds and revisions separate, even on the same release."""
    config = defaultdict(list)
    other = []
    for source in ("models", "effort", "farm", "fable", "nemo", "context"):
        for r in data[source]["trials"]:
            task = "farm" if source == "farm" else r["task"]
            checks = r.get("checks") or {}
            row = dict(
                id=r["id"],
                task=task,
                model=r["model"],
                harness=r["harness"],
                effort=r["effort"],
                build=r["build"],
                revision=r["revision"],
                condition=r.get("condition"),
                branch=r.get("branch"),
                study=source,
                settings_sha256=r.get("settings_sha256"),
                brief_sha256=r.get("brief_sha256"),
                budget_s=r.get("budget_s", data[source].get("limit_s")),
                status=r.get("status", "observed"),
                verified=sum(value == "verified" for value in checks.values()),
                total=len(checks),
            )
            if task not in ("lighthouse", "village", "farm") or not checks:
                other.append(row)
                continue
            config[row["model"], row["harness"], row["effort"], row["build"], row["revision"]].append(row)
    results = []
    for (model, harness, effort, build, revision), rows in config.items():
        by_task = {}
        for task in ("lighthouse", "village", "farm"):
            group = [r for r in rows if r["task"] == task]
            if group:
                by_task[task] = [sum(r["verified"] for r in group), sum(r["total"] for r in group)]
        # Keep coverage first so a single fully checked brief cannot outrank three.
        results.append(
            dict(
                model=model,
                harness=harness,
                effort=effort,
                build=build,
                revision=revision,
                conditions=sorted({r["condition"] for r in rows if r["condition"]}),
                coverage=len(by_task),
                checks=by_task,
                runs=rows,
                verified=sum(r["verified"] for r in rows),
                total=sum(r["total"] for r in rows),
            )
        )
    need(results, "No comparable model trials")

    def order(row):
        return (row["coverage"], row["verified"] / row["total"], release(row["build"]))

    results.sort(key=order, reverse=True)
    return results, other


def read_evidence(root=None):
    data, pins = {}, {}
    for name, schema in SOURCES.items():
        path = (Path(root) if root else DATA) / (name + ".json")
        raw = path.read_bytes()
        doc = json.loads(raw)
        need(doc.get("schema") == "matterbench." + schema, "Review changed benchmark schema for " + name)
        pins[name] = digest(raw)
        data[name] = doc
    return data, pins


def policy(root=None):
    data, pins = read_evidence(root)
    candidates, other = leaderboard(data)
    best = candidates[0]
    guide = {}
    guide_source = set()
    for r in data["worlds"]["runs"]:
        guide_source.add((r["branch"], r["revision"]))
        done, total = guide.setdefault(r["condition"], [0, 0])
        checks = r["checks"]
        guide[r["condition"]] = [done + sum(c == "verified" for c in checks.values()), total + len(checks)]
    need(
        len(guide_source) == 1 and guide and all(g[1] for g in guide.values()),
        "Guide studies changed. Review comparison conditions.",
    )
    instruction = max(guide, key=lambda k: guide[k][0] / guide[k][1])
    guide_branch, guide_revision = next(iter(guide_source))
    probed = [
        r for r in data["iterations"]["iterations"] if r["revision"] == REVISION and r["build"] == SERVER
    ]
    need(
        len(probed) == 1
        and {"Vox:Add", "Vox:Remove", "Box", "Capsule", "Cylinder", "Sphere"} <= set(probed[0]["declared"]),
        "The selected Studio profile is missing the required native tools",
    )
    templates = {
        str(p.relative_to(HERE)): digest(p.read_bytes())
        for sub in ("lua", "briefs")
        for p in sorted((HERE / sub).rglob("*"))
        if p.is_file()
    }
    compatible = (best["model"], best["harness"]) == HOSTED and best["effort"] in {
        "medium",
        "high",
        "xhigh",
    }
    methods = {p.name: digest(p.read_bytes()) for p in sorted(HERE.glob("*.py"))}
    for instrument in (
        "web/sweep.js",
        "web/support.js",
        "web/stock.js",
        "web/pages.js",
        "web/volume.js",
        "web/ride.js",
        "web/ride_view.js",
        "web/ride_check.js",
        "web/layers.js",
        "web/sections.js",
        "web/interfaces.js",
        "web/walls.js",
        "web/axial.js",
        "web/clearance.js",
        "checks/controls.lua",
        "checks/outcomes.lua",
        "checks/sorter.lua",
        "checks/sight.lua",
        "checks/sight_lines.lua",
        "checks/cart.lua",
        "checks/native_motion.lua",
        "checks/rider.lua",
        "checks/clearance.lua",
        "checks/preview.lua",
    ):
        methods[instrument] = digest((HERE / instrument).read_bytes())
    pin = digest(encode([pins, templates, methods, VERSION, SERVER, CLIENT, REVISION]))
    return dict(
        schema="matterfactory.policy/1",
        version=VERSION,
        revision=pin,
        recommendation=best,
        candidates=candidates,
        other_outcomes=other,
        original_hinge=[dict(id=r["id"], status=r["status"]) for r in data["study"]["runs"]],
        blocked=[r["model"] for r in data["models"]["unavailable"]],
        guides=guide,
        guide=instruction,
        guide_source=dict(branch=guide_branch, revision=guide_revision),
        strategy=dict(
            model_conditions=best["conditions"],
            guidance=instruction,
            capture="wait for a visual-ready signal and settle for at least 2 seconds",
            maker="single draw in an isolated design workspace",
            validation="trusted compiler, server inspection, duplicate and fresh guest",
        ),
        props=votes(data["cutaway"]),
        prop_comparison=dict(
            models=data["props"]["models"], measurements=data["props"]["comparison"]["table"]
        ),
        evidence=pins,
        method_sha256=methods,
        runtime=dict(
            server=SERVER,
            client=CLIENT,
            revision=REVISION,
            branch=probed[0]["branch"],
            guide_sha256=probed[0]["voxel_guide_sha256"],
        ),
        instructions=templates,
        compatible=compatible
        and release(best["build"])[0] == release(SERVER)[0]
        and all(r["branch"] in (None, probed[0]["branch"]) for r in best["runs"])
        and all(c in ("settled-v1", "indexed-v1", "original") for c in best["conditions"])
        and instruction in ("indexed-v1", "settled-v1", "original"),
        limits="One exploratory draw per condition in several comparisons. Tools, hosting, patches and timing differ. No established winner for interactive prefabs.",
    )


def select(flow, creator):
    """Keep actual dispatch distinct from research conditions. No automatic provider fallback."""
    choice = flow["recommendation"]
    if creator == "codex":
        need(
            flow["compatible"],
            "New leading workflow requires a reviewed host or harness. No model was started.",
        )
        return dict(
            creator=creator,
            model=choice["model"],
            harness=choice["harness"],
            effort=choice["effort"],
            provider="OpenAI hosted",
            workflow=flow["revision"],
        )
    need(creator in ("workshop", "import", "rebake"), "Unknown creator")
    return dict(
        creator=creator,
        model=None,
        harness="Local recipe compiler " + VERSION,
        effort=None,
        provider=None,
        workflow=flow["revision"],
    )
