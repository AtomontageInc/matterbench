"""Check the farm trials, the cutaway props and the Slab prop catalogue offline.

Scores are recounted from the recorded outcomes and from both rounds of every
judgement. Run beside the downloaded data, or from the repository with --media.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import re

FARM_RECORD = "cfc001bec6b3515a5c525bbef1266ec47d575fcc257ccdb8dc7bc5a0c51dd08a"
CUTAWAY_RECORD = "45342bf59e17175922d16cba9384e39052e972a57048d37707a335fc2ecb8cad"
PROPS_RECORD = "fef110b09398e4086ac31e14a502f8f7af16c1749def6c991039b0c96ef10e8f"
PROPS_TABLE = "aa408b9f8510dc303dc5481fa095e0339b280eabf252bb107e0148e17faa9bcb"
FARM_CHECKS = (
    "setting",
    "crops",
    "barn",
    "species",
    "behavior",
    "audio",
    "refill",
    "approach",
    "eat",
    "repeat",
    "style",
    "touch",
    "medium",
)
FARM_MODELS = {
    "astra-farm": "gpt-6.3-astra",
    "opus-farm": "claude-opus-5-6",
    "sonnet-farm": "claude-sonnet-5-6",
}
FARM_FRAMES = ("arrival", "overview", "barn", "cow", "eating", "portrait", "landscape")
FIRST_ROUND = {"opus": "claude-opus-5-6", "sonnet": "claude-sonnet-5-6", "haiku": "claude-haiku-5-5"}
CONTEST = ("astra", "opus", "sonnet", "fable")
CUTAWAY_MODELS = {"astra": "gpt-6.3-astra", "fable": "claude-fable-5-2"} | FIRST_ROUND
CUTAWAY_JUDGES = ("claude-opus-5-5", "gpt-6.2-astra")
CUTAWAY_PROPS = ("safe", "stove", "vending", "compressor", "piano", "beehive")
PROP_MODELS = {"opus": "claude-opus-5-6", "astra": "gpt-6.3-astra"}
PROP_BATCHES = {"Rail and cargo": 27, "Street and shops": 27}
OUTCOMES = {"verified", "partial", "failed", "unverified"}


def require(condition, issue):
    if not condition:
        raise ValueError(issue)


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def load(folder, name, expected):
    blob = (folder / name).read_bytes()
    require(digest(blob) == expected, f"Checksum mismatch for {name}")
    return blob


def score(row):
    return sum(v == "verified" for v in row["checks"].values()), len(row["checks"])


def check_farm(doc):
    require(
        doc["schema"] == "matterbench.farm/1" and doc["attempts_per_model"] == 1, "Unexpected farm study"
    )
    rows = {r["id"]: r for r in doc["trials"]}
    require(len(rows) == len(doc["trials"]) and set(rows) == set(FARM_MODELS), "Missing farm attempt")
    require(len({r["prompt_clock_masked_sha256"] for r in rows.values()}) == 1, "Farm requests differ")
    for key, row in rows.items():
        require(row["model"] == FARM_MODELS[key] and row["effort"] == "high", f"Wrong model for {key}")
        require(tuple(row["checks"]) == FARM_CHECKS, f"Missing requirement for {key}")
        require(set(row["checks"].values()) <= OUTCOMES, f"Unknown outcome for {key}")
        require(set(row["evidence"]) == set(FARM_CHECKS), f"Missing evidence for {key}")
        require(0 < row["elapsed_s"] <= doc["limit_s"] + 15, f"Time limit exceeded for {key}")
        require({k + ".jpg" for k in FARM_FRAMES} == set(row["frames"]), f"Missing view for {key}")
        require(
            re.fullmatch(r"https://play\.virtualmatter\.ai/p/[a-z0-9-]+", row["play"]), "Wrong player link"
        )
    return {key: rows[key] for key in FARM_MODELS}


def verdict(rounds, a, b, side):
    """A model wins only when both presentation orders agree."""
    winners = {r[r[side]] if r[side] in ("X", "Y") else None for r in rounds}
    require(len(rounds) == 2 and {r["X"] for r in rounds} == {a, b}, "Missing judging order")
    winner = winners.pop() if len(winners) == 1 else None
    return winner or "tie"


def check_cutaway(doc):
    require(
        doc["schema"] == "matterbench.cutaway/2" and doc["models"] == CUTAWAY_MODELS, "Wrong prop study"
    )
    answers = {(r["prop"], r["model"]): r for r in doc["answers"]}
    require(
        set(answers) == {(p, m) for p in CUTAWAY_PROPS for m in CUTAWAY_MODELS}
        and len(answers) == len(doc["answers"]),
        "Missing prop answer",
    )
    require(set(doc["prompts"]) == set(CUTAWAY_PROPS), "Missing prop brief")
    for (prop, model), row in answers.items():
        require(row["prompt_sha256"] == doc["prompts"][prop], f"Different brief for {model} {prop}")
    return answers, first_round(doc, answers), panel(doc, answers)


def panel(doc, answers):
    """Two judges outside the contest, one from each maker, each in both orders.

    A judge names a winner only when both orders agree. A model wins the pair when
    one judge names it and the other does not name its opponent.
    """
    require(tuple(doc["judges"]) == CUTAWAY_JUDGES, "Unexpected judges")
    require(not set(doc["judges"]) & set(doc["models"].values()), "A judge is also a contestant")
    results, used = {}, 0
    for prop in CUTAWAY_PROPS:
        for i, a in enumerate(CONTEST):
            for b in CONTEST[i + 1 :]:
                require(
                    all(answers[prop, m]["status"] == "built" for m in (a, b)), "Judged a missing build"
                )
                named = {}
                for judge in CUTAWAY_JUDGES:
                    rounds = [
                        r
                        for r in doc["panel"]
                        if r["judge"] == judge and r["prop"] == prop and {r["X"], r["Y"]} == {a, b}
                    ]
                    used += len(rounds)
                    named[judge] = {s: verdict(rounds, a, b, s) for s in ("outside", "inside")}
                results[prop, a, b] = dict(judges=named)
                for side in ("outside", "inside"):
                    found = {v[side] for v in named.values()} - {"tie"}
                    results[prop, a, b][side] = found.pop() if len(found) == 1 else "tie"
    require(used == len(doc["panel"]), "Unknown judgement")
    return results


def standing(results, model, side, prop=None, judge=None):
    """Wins, ties and losses for one model against the others."""
    count = dict(win=0, tie=0, loss=0)
    for (name, *pair), row in results.items():
        if model in pair and prop in (None, name):
            winner = (row["judges"][judge] if judge else row)[side]
            count["tie" if winner == "tie" else "win" if winner == model else "loss"] += 1
    return tuple(count.values())


def first_round(doc, answers):
    """The first three models, judged by Claude Fable 5.2 before it joined."""
    names = list(FIRST_ROUND)
    results, used = {}, 0
    for prop in CUTAWAY_PROPS:
        for i, a in enumerate(names):
            for b in names[i + 1 :]:
                built = [answers[prop, m]["status"] == "built" for m in (a, b)]
                rounds = [r for r in doc["judgements"] if r["prop"] == prop and {r["X"], r["Y"]} == {a, b}]
                used += len(rounds)
                if all(built):
                    results[prop, a, b] = {s: verdict(rounds, a, b, s) for s in ("outside", "inside")}
                else:
                    require(not rounds and any(built), "Judged a missing build")
                    winner = a if built[0] else b
                    results[prop, a, b] = dict(outside=winner, inside=winner, forfeit=True)
    require(used == len(doc["judgements"]), "Unknown judgement")
    return results


def tally(results, a, b, side):
    """Wins for a, ties, wins for b."""
    found = [r[side] for (_, x, y), r in results.items() if (x, y) == (a, b)]
    return found.count(a), found.count("tie"), found.count(b)


def described(row, name):
    require(row["label"] and row["what"] and row["mats"] and row["inside"], f"Incomplete design for {name}")
    require(all(len(m) == 3 and all(m) for m in row["mats"]), f"Part without a material in {name}")


def check_props(doc):
    """Every design names its model, and both whole batches are compared."""
    rows = doc["props"]
    require(doc["schema"] == "matterbench.props/2", "Wrong catalogue")
    require({k: v["model"] for k, v in doc["models"].items()} == PROP_MODELS, "Wrong prop models")
    require(len({v["effort"] for v in doc["models"].values()}) == 1, "Prop effort differs")
    require(len(rows) == len({r["id"] for r in rows}) == 222, "Missing prop design")
    require(sum(r["slots"] for r in rows) == 1298, "Wrong number of places")
    for r in rows:
        require(re.fullmatch(r"[a-z0-9_]+", r["id"]), "Unsafe prop name")
        require(r["model"] == "opus", f"No model named for {r['id']}")
        described(r, r["id"])
        require(("astra" in r) == (r["fam"] in PROP_BATCHES), f"Selected comparison for {r['id']}")
        if "astra" in r:
            other = r["astra"]
            require(other["status"] in ("built", "missing"), f"Unknown outcome for {r['id']}")
            for side in (r, other) if other["status"] == "built" else (r,):
                fit, places = side["checks"]["fit"]
                require(0 <= fit <= places == r["slots"], f"Wrong number of places for {r['id']}")
            if other["status"] == "built":
                described(other, r["id"])
    for family, count in PROP_BATCHES.items():
        require(sum(r["fam"] == family for r in rows) == count, f"Missing prop in {family}")
    return rows


def compared(props):
    return [r for r in props if "astra" in r]


def media(farm, cutaway, props):
    """Every published picture and its recorded hash."""
    for key, row in farm.items():
        for name, sha in row["frames"].items():
            yield f"media/farm/{key}/{name}", sha
    for (prop, model), row in cutaway.items():
        if row["status"] == "built":
            yield f"media/cutaway/{model}-{prop}.jpg", row["frame"]
            yield f"media/cutaway/drawn-{model}-{prop}.jpg", row["drawing"]
    for row in props:
        yield f"media/props/{row['id']}.jpg", row["sheet"]
        yield f"media/prop-thumbs/{row['id']}.jpg", row["thumb"]
        for key, side in (("opus", row), ("astra", row.get("astra", {}))):
            if "pair" in side:
                yield f"media/prop-pairs/{key}-{row['id']}.jpg", side["pair"]
        if "sheet" in row.get("astra", {}):
            yield f"media/props/astra-{row['id']}.jpg", row["astra"]["sheet"]


def validate(folder, *, images=False):
    folder = Path(folder)
    farm = check_farm(json.loads(load(folder, "farm.json", FARM_RECORD)))
    answers, _, results = check_cutaway(json.loads(load(folder, "cutaway.json", CUTAWAY_RECORD)))
    props = check_props(json.loads(load(folder, "props.json", PROPS_RECORD)))
    table = list(csv.reader(load(folder, "props.csv", PROPS_TABLE).decode().splitlines()))
    expected = [
        (p["id"], PROP_MODELS[key])
        for p in props
        for key, side in (("opus", p), ("astra", p.get("astra", {})))
        for _ in side.get("mats", ())
    ]
    require([(r[0], r[1]) for r in table[1:]] == expected, "Material table differs")
    if images:
        for name, sha in media(farm, answers, props):
            load(folder, name, sha)
    return farm, answers, results, props


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--media", action="store_true", help="Also check every picture in the repository")
    options = parser.parse_args()
    here = Path(__file__).resolve().parent
    folder = here if (here / "farm.json").is_file() else here.parent / "website/bench/data"
    farm, _, results, props = validate(folder, images=options.media)
    for key, row in farm.items():
        good, total = score(row)
        print(f"{key}: {good}/{total} verified")
    for side in ("outside", "inside"):
        for model in CONTEST:
            print("Cut open,", side, model, "wins / ties / losses", standing(results, model, side))
    print(len(props), "prop designs by Claude Opus 5.6 with a material for every listed part")
    print(len(compared(props)), "of them also made by GPT-6.3 Astra")


if __name__ == "__main__":
    main()
