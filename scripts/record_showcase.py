"""Copy the reviewed farm, cutaway and catalogue results from the private labs. No editor or model calls."""

import argparse
import csv
import io
import json
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from matterbench import showcase  # noqa: E402
from matterbench.hinge import digest  # noqa: E402

DATA = ROOT / "website/bench/data"
# Public name and reviewed file for each view. All come from a signed-out guest.
FRAMES = {
    "arrival.jpg": "arrival.jpg",
    "overview.jpg": "play-overview.jpg",
    "barn.jpg": "play-barn-inside.jpg",
    "cow.jpg": "play-cow.jpg",
    "eating.jpg": "play-eating.jpg",
    "portrait.jpg": "play-portrait.jpg",
    "landscape.jpg": "play-landscape.jpg",
}


def save(name, value):
    body = (json.dumps(value, indent=1, ensure_ascii=False) + "\n").encode()
    (DATA / name).write_bytes(body)
    print(name, digest(body))


def copy(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    return digest(target.read_bytes())


def farm(lab):
    result = json.loads((lab / "RESULT.json").read_text())
    task = json.loads((ROOT / "tasks/farm.json").read_text())
    rows = []
    for slot, trial in result["trials"].items():
        key = slot.replace("-farm", "") + "-farm"
        settings = json.loads((lab / "records" / slot / "original/settings.json").read_text())
        frames = {}
        for public, source in FRAMES.items():
            path = lab / "media" / trial["model"] / source
            if path.is_file():
                frames[public] = copy(path, DATA / "media/farm" / key / public)
        checks = {k: v["outcome"] for k, v in trial["criteria"].items()}
        checks["touch"] = trial["touch"]["outcome"]
        checks["medium"] = "verified" if trial["medium"]["outcome"].startswith("verified") else "failed"
        rows.append(
            dict(
                id=key,
                model=trial["model"],
                harness=re.sub(r"^([\d.]+) \((.+)\)$", r"\2 \1", trial["harness"]),
                effort=trial["effort"],
                build=trial["build"]["version"],
                revision=trial["build"]["hash"],
                region=trial["region"],
                started=settings["start"],
                elapsed_s=trial["elapsed_s"],
                timeout=trial["timeout"],
                output_tokens=trial["output_tokens"],
                tools=trial["tools"],
                prompt_clock_masked_sha256=trial["prompt_clock_masked_sha256"],
                play=trial["play_link"],
                checks=checks,
                evidence={k: v["evidence"] for k, v in trial["criteria"].items()}
                | {
                    "touch": trial["touch"]["evidence"],
                    "medium": "Rays and occupancy samples at walls, roofs, props and animal bodies. No project meshes.",
                },
                frames=frames,
            )
        )
    save(
        "farm.json",
        dict(
            schema="matterbench.farm/1",
            task=dict(
                id="farm",
                version=task["version"],
                sha256=digest((ROOT / "tasks/farm.json").read_bytes()),
            ),
            limit_s=1800,
            attempts_per_model=1,
            notes=result["public_notes"],
            trials=rows,
        ),
    )


def cutaway(lab, catalogue):
    from PIL import Image

    fields = ("prop", "X", "Y", "outside", "inside", "why_outside", "why_inside")
    panel = []
    for path in sorted((lab / "judge2").glob("*.json")):
        row = json.loads(path.read_text())
        panel.append({k: row[k] for k in ("judge", *fields)})
    judged = []
    for path in sorted((lab / "judge").glob("*.json")):
        row = json.loads(path.read_text())
        judged.append({k: row[k] for k in fields})
    answers = []
    engine = {
        (p, m): r[0]
        for name in ("engine", "engine2")
        for p, m, r in json.loads((lab / f"{name}.json").read_text())
    }
    for row in json.loads((lab / "measures2.json").read_text()):
        name = f"{row['model']}-{row['prop']}"
        source = lab / "out" / (name + ".lua")
        meta = json.loads((lab / "out" / (name + ".json")).read_text())
        item = {k: v for k, v in row.items() if k not in ("materials", "voxel_m")}
        item |= dict(
            elapsed_s=meta["elapsed_s"],
            harness=meta.get("harness", "Claude Code"),
            prompt_sha256=meta["prompt_sha256"],
            source_sha256=digest(source.read_bytes()),
        )
        if row["status"] == "built":
            _, done, faults = engine[row["prop"], row["model"]].split()[:3]
            item["engine"] = dict(operations=int(done), rejected=int(faults))
            # Whole on the left, front half removed on the right.
            pair = Image.new("RGB", (1040, 450))
            for i, end in enumerate(("", "-open")):
                shot = Image.open(lab / "engine" / f"{name}{end}.png").convert("RGB")
                w, h = shot.size
                pair.paste(shot.crop((int(w * 0.2), 0, int(w * 0.85), h)).resize((520, 450)), (520 * i, 0))
            old = catalogue / "bench" / (name + ".jpg")
            target = DATA / "media/cutaway" / (name + ".jpg")
            item["frame"] = copy(old, target) if old.is_file() else picture(pair, target)
            drawing = Image.open(lab / "dark" / (name + ".png")).convert("RGB")
            item["drawing"] = picture(drawing, target.with_name("drawn-" + target.name), 84)
        answers.append(item)
    save(
        "cutaway.json",
        dict(
            schema="matterbench.cutaway/2",
            dates=dict(first_round="2026-12-24", contest="2026-12-25"),
            plan_sha256=digest((lab / "PLAN.md").read_bytes()),
            amendment_sha256=digest((lab / "AMENDMENT-1.md").read_bytes()),
            prompts={p.stem: digest(p.read_bytes()) for p in sorted((lab / "prompts").glob("*.txt"))},
            models=showcase.CUTAWAY_MODELS,
            judges=showcase.CUTAWAY_JUDGES,
            first_round_judge="claude-fable-5-2",
            answers=answers,
            panel=panel,
            judgements=judged,
        ),
    )


def picture(image, target, quality=80):
    body = io.BytesIO()
    image.save(body, "JPEG", quality=quality, optimize=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(body.getvalue())
    return digest(body.getvalue())


def pictures(lab, model, prefix, name, versus):
    """The dark sheet, a thumbnail of its first panel, and the whole prop beside its cutaway."""
    from PIL import Image

    sheet = Image.open(lab / "dark" / model / f"{name}.png").convert("RGB")
    # The same drawing without panel names.
    plain = Image.open(lab / "plain" / model / f"{name}.png").convert("RGB")
    whole = plain.crop((8, 72, 498, 442))
    found = dict(sheet=picture(sheet, DATA / "media/props" / f"{prefix}{name}.jpg", 82))
    if versus:
        pair = Image.new("RGB", (980, 370))
        pair.paste(whole, (0, 0))
        pair.paste(plain.crop((8, 464, 498, 834)), (490, 0))
        found["pair"] = picture(pair, DATA / "media/prop-pairs" / f"{versus}-{name}.jpg", 84)
    if not prefix:
        small = whole.resize((400, 302), Image.LANCZOS)
        found["thumb"] = picture(small, DATA / "media/prop-thumbs" / f"{name}.jpg")
    return found


def props(catalogue, lab):
    study = json.loads((lab / "RESULT.json").read_text())
    rows = []
    for prop in json.loads((catalogue / "props.json").read_text()):
        name = prop["id"]
        both = name in study["props"]
        row = dict(prop, model="opus")
        row |= pictures(lab, "opus", "", name, "opus" if both else "")
        if both:
            row["checks"] = study["props"][name]["opus"]
            other = study["props"][name]["astra"]
            if other["status"] == "built":
                other = other | pictures(lab, "astra", "astra-", name, "astra")
            row["astra"] = other
        rows.append(row)
    save(
        "props.json",
        dict(
            schema="matterbench.props/2",
            models=study["models"],
            comparison=study["comparison"],
            props=rows,
        ),
    )
    table = io.StringIO()
    out = csv.writer(table, lineterminator="\n")
    out.writerow(("id", "model", "name", "family", "places", "material", "parts", "description"))
    for p in rows:
        for key, side in (("opus", p), ("astra", p.get("astra", {}))):
            for material, parts, text in side.get("mats", ()):
                model = showcase.PROP_MODELS[key]
                out.writerow((p["id"], model, side["label"], p["fam"], p["slots"], material, parts, text))
    (DATA / "props.csv").write_text(table.getvalue())
    print("props.csv", digest(table.getvalue().encode()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--farm", type=Path)
    parser.add_argument("--cutaway", type=Path)
    parser.add_argument("--catalogue", type=Path)
    parser.add_argument("--props", type=Path, help="Lab with the second model's props and the dark sheets")
    args = parser.parse_args()
    if args.farm:
        farm(args.farm.expanduser())
    if args.cutaway:
        cutaway(args.cutaway.expanduser(), args.catalogue.expanduser())
    if args.props:
        props(args.catalogue.expanduser(), args.props.expanduser())
