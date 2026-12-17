"""Recheck the reviewed object pilot with no model, editor or network access."""

import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import grade  # noqa: E402
import runner  # noqa: E402

briefs = runner.briefs
LOCK = "f0f5b08ae68c97b7ffd0d07fd82b4c338d6dddca103f4f0d2ab33b7a5a3a98e4"
RESULTS = HERE / "results"
ROOT = "/phase2/objects/"
FILES = ("prompt.txt", "source.txt", "receipt.json", "checked.json")
OBS = ("controls.json", "geometry.json", "render.jpg", "desktop.jpg", "portrait.jpg", "landscape.jpg")
LIMIT = {"object": [6], "changes": [4], "photo": [6], "iteration": [4, 6, 8]}
NOTES = {
    "object-1": "All six features measured. The first-person view shows the reflective band and the four bolts surround the shaft.",
    "object-2": "The replacement has a black cap and a lighter gray foot. Both bollards meet the same six requirements.",
    "photo-1": "The response omits an opening bracket for the part list. No image could be measured.",
    "photo-2": "The cone is too narrow. Its orange outline is 45.2% as wide as it is high, compared with 65.7% in the photo. Normalizing the two outlines separately gives 91.4% overlap and hides much of this difference.",
    "changes-1": "The bottom of the amber sphere meets the top of the bar at 0.92 m.",
    "changes-2": "The warning sphere sits partly inside the bar. Its bottom is at 0.85 m and the top of the bar is at 0.92 m.",
    "iteration-1": "The player shows three short boards side by side, with the center board unsupported. The overall seat spans about 1.8 × 0.5 m and gaps are visible. The fixed checks require three long boards running along X. That orientation rule also excludes this seat from the size and gap checks. The first edit omitted the outer list. The second edit had no input.",
    "iteration-2": "The first response omits an opening bracket for the part list. Neither edit had a usable input.",
}


def require(cond, why):
    if not cond:
        raise ValueError(why)


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return runner.digest(path.read_bytes())


def check_motion(traces):
    require(set(traces) == {"desktop", "portrait", "landscape"}, "Expected three layouts")
    for layout, trace in traces.items():
        a = trace["before"]
        b = trace["during"]
        require(
            math.hypot(b["x"] - a["x"], b["z"] - a["z"]) > 0.06
            and abs(b["yaw"] - a["yaw"]) > 0.25
            and (layout == "desktop" or b["fingers"] == 2)
            and trace["released"] == trace["still"]
            and not trace["still"]["fingers"]
            and trace["overview"]["mode"] == "overview"
            and trace["reset"] == a
            and trace["passed"] is True,
            f"Control trace differs on {layout}",
        )


def observe(folder, family, turn, text, photo):
    saved = read(folder / "checked.json")
    try:
        submitted = runner.resolve(text)
    except ValueError:
        require(
            saved == {"controls": {}, "checks": {}, "failure": "No valid construction"},
            "Invalid source credited",
        )
        return False, {}
    geom = read(folder / "geometry.json")
    measured = geom["parts"]
    require(len(measured) == len(submitted) > 0, "Missing parts")
    for part, attrs in zip(submitted, measured, strict=True):
        require(
            part[0] == attrs["name"]
            and part[2].lower() == attrs["color"].lower()
            and all(abs(x - y) < 1e-5 for x, y in zip(part[3:6], attrs["center"], strict=True))
            and attrs["visible"]
            and attrs["vertices"] > 0,
            "Mismatch between output and player",
        )
    if family == "changes":
        checks = grade.changes(measured)
    elif family == "photo":
        if photo:
            checks, metrics = grade.photo_checks(measured, folder / "render.jpg")
            require(metrics == read(folder / "silhouette.json"), "Outline mismatch")
        else:
            checks = saved["checks"]
    elif family == "iteration":
        checks = grade.bench_checks(measured, turn)
    else:
        checks = grade.object_checks(measured, geom["hits"])
    traces = read(folder / "controls.json")
    check_motion(traces)
    require(saved["controls"] == {k: v["passed"] for k, v in traces.items()}, "Control result")
    require(checks == saved["checks"] and len(checks) == LIMIT[family][turn - 1], "Score mismatch")
    return True, checks


def review(trial, family, mode, *, photo=True):
    title, tasks = briefs.TASKS[family]
    previous = None
    prior = set()
    retained = possible = tokens = 0
    history = []
    assets = []
    for turn, _ in enumerate(tasks, 1):
        folder = RESULTS / trial / str(turn)
        if turn > 1 and previous is None:
            require(not folder.exists(), "Edit follows a missing input")
            break
        prompt = briefs.prompt(family, mode, turn, previous)
        meta = read(folder / "receipt.json")
        text = (folder / "source.txt").read_text()
        require((folder / "prompt.txt").read_text() == prompt, "Unexpected prompt")
        expected = dict(
            trial=trial,
            family=family,
            scaffold_mode=mode,
            turn=turn,
            inputs_sha256=LOCK,
            tools_used=0,
            external_tools=0,
            workspace_empty=True,
            object_count=1,
            harness_id="claude-code",
            harness_version="2.1.282 (Claude Code)",
            model_id="claude-sonnet-5",
            max_seconds=180,
            timeout=False,
            completed=True,
            turns=1,
            request_sha256=runner.digest(runner.message(prompt, family == "photo")),
            prompt_sha256=sha(folder / "prompt.txt"),
            source_sha256=sha(folder / "source.txt"),
            source_bytes=len(text.encode()),
        )
        require(all(meta[k] == v for k, v in expected.items()), "Receipt mismatch")
        tokens += meta["output_tokens"]
        valid, checks = observe(folder, family, turn, text, photo)
        require(valid is meta["valid"], "Source validity changed")
        passed = {k for k, v in checks.items() if v is True or v == "applied"}
        retained += len(passed & prior)
        possible += len(prior)
        history.append(
            dict(
                turn=turn,
                valid=valid,
                verified=len(passed),
                applicable=LIMIT[family][turn - 1],
                retained=len(passed & prior),
                previous=len(prior),
                lost=sorted(prior - passed),
                checks=checks,
                source_bytes=meta["source_bytes"],
                output_tokens=meta["output_tokens"],
                duration_s=meta["duration_s"],
                source_sha256=meta["source_sha256"],
                prompt_sha256=meta["prompt_sha256"],
            )
        )
        prior, previous = passed, text if valid else None
        files = FILES
        if valid:
            files += OBS
            if family == "photo":
                files += ("silhouette.json",)
        assets.extend(folder / name for name in files)
    last = history[-1]
    url = ROOT + "results/" + trial + "/"
    base = url + str(last["turn"]) + "/"
    row = {
        k: meta[k]
        for k in (
            "model_id",
            "harness_id",
            "harness_version",
            "max_context_tokens",
            "max_output_tokens",
            "object_count",
            "scaffold_mode",
            "turn",
            "source_bytes",
            "source_sha256",
        )
    }
    row.update(
        family=family,
        trial_id=trial,
        comparison=family + "-pilot-1",
        title=f"{title} {trial[-1]}",
        task=title,
        environment="Three.js",
        output_tokens=tokens,
        token_limit_source="model metadata",
        condition_id="objects-01",
        brief_sha256=runner.digest("\n\n".join(tasks).encode()),
        record=url + "summary.json",
        url=url,
        prompt=base + "prompt.txt",
        render=base + "render.jpg" if last["valid"] else None,
        complete=last["turn"] == len(tasks),
        planned=len(tasks),
        valid=last["valid"],
        earned=last["verified"],
        possible=last["applicable"],
        review=NOTES[trial],
    )
    if family == "photo":
        row["photo"] = ROOT + "reference.jpg"
    elif family == "changes":
        counts = Counter(last["checks"].values())
        row.update(
            applied=counts["applied"],
            unchanged=counts["unchanged"],
            failed=4 - counts["applied"] - counts["unchanged"],
        )
    elif family == "iteration":
        row.update(earned=retained, possible=possible, retained=retained, previous=possible)
    return row, {**row, "history": history, "unrun": list(range(len(history) + 1, len(tasks) + 1))}, assets


def build(*, write=False, photo=True):
    require(runner.verify() == LOCK, "Unexpected input version")
    trials = []
    files = [HERE / "reference.jpg", HERE / "inputs.json", HERE / "PROTOCOL.md"]
    for entry in briefs.assignments():
        row, summary, assets = review(*entry, photo=photo)
        path = RESULTS / row["trial_id"] / "summary.json"
        if write:
            runner.save(path, summary)
        require(read(path) == summary, "Summary disagrees with evidence")
        trials.append(row)
        files.extend([path, *assets])
    require({p for p in RESULTS.rglob("*") if p.is_file()} == set(files[3:]), "Unexpected result file")
    index = HERE.parent / "family-trials.json"
    manifest = HERE / "sha256.txt"
    hashes = "".join(f"{sha(p)}  {p.relative_to(HERE)}\n" for p in sorted(files))
    if write:
        require(read(index) == [], "Pilot rows already exist")
        manifest.write_text(hashes)
        index.write_text(json.dumps(trials, indent=2, ensure_ascii=False) + "\n")
    require(manifest.read_text() == hashes, "Object evidence checksum mismatch")
    require(read(index) == trials, "Family index mismatch")
    return files + [manifest]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--assemble", action="store_true", help="Assemble once from a separately reviewed collection"
    )
    files = build(write=parser.parse_args().assemble)
    rows = read(HERE.parent / "family-trials.json")
    print(
        f"Verified {len(rows)} trials, {sum(r['turn'] for r in rows)} responses and {len(files)} evidence files."
    )
