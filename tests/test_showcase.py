"""Farm scores, blinded prop judgements and the design catalogue."""

import copy
import json
from pathlib import Path
import runpy

import pytest

from matterbench import showcase

DATA = Path("website/bench/data")


def record(name):
    return json.loads((DATA / name).read_bytes())


def test_reviewed_records_and_every_picture():
    farm, answers, results, props = showcase.validate(DATA, images=True)
    _, first, _ = showcase.check_cutaway(record("cutaway.json"))
    assert list(farm) == ["astra-farm", "opus-farm", "sonnet-farm"]
    assert showcase.score(farm["opus-farm"]) == (12, 13)
    assert showcase.score(farm["sonnet-farm"]) == (10, 13)
    assert showcase.tally(first, "opus", "sonnet", "outside") == (3, 1, 2)
    assert showcase.tally(first, "opus", "sonnet", "inside") == (2, 2, 2)
    assert showcase.tally(first, "opus", "haiku", "inside") == (6, 0, 0)
    assert len(answers) == 30 and len(props) == 222


def test_a_win_needs_both_judging_orders():
    doc = record("cutaway.json")
    row = next(r for r in doc["judgements"] if (r["prop"], r["X"], r["Y"]) == ("safe", "opus", "sonnet"))
    row["outside"] = "Y"
    _, first, _ = showcase.check_cutaway(doc)
    assert first["safe", "opus", "sonnet"]["outside"] == "tie"


def test_a_pair_needs_one_judge_and_no_opposing_judge():
    doc = record("cutaway.json")

    def vote(*winners):
        for judge, winner in zip(showcase.CUTAWAY_JUDGES, winners, strict=True):
            for row in doc["panel"]:
                if (
                    row["judge"] == judge
                    and row["prop"] == "safe"
                    and {row["X"], row["Y"]} == {"astra", "opus"}
                ):
                    row["outside"] = "X" if winner in ("tie", row["X"]) else "Y"
        return showcase.check_cutaway(doc)[2]["safe", "astra", "opus"]["outside"]

    assert vote("astra", "astra") == vote("astra", "tie") == vote("tie", "astra") == "astra"
    assert vote("tie", "opus") == "opus"
    assert vote("astra", "opus") == vote("tie", "tie") == "tie"


def test_every_model_got_the_same_prop_briefs_and_no_judge_competed():
    doc = record("cutaway.json")
    assert not set(doc["judges"]) & set(doc["models"].values())
    for prop, digest in doc["prompts"].items():
        assert {r["prompt_sha256"] for r in doc["answers"] if r["prop"] == prop} == {digest}


@pytest.mark.parametrize("kind", ["missing", "outcome", "prompt", "link", "time", "view", "evidence"])
def test_farm_record_fails_closed(kind):
    doc = record("farm.json")
    row = doc["trials"][0]
    if kind == "missing":
        doc["trials"].pop()
    if kind == "outcome":
        row["checks"]["audio"] = "passed"
    if kind == "prompt":
        row["prompt_clock_masked_sha256"] = "0" * 64
    if kind == "link":
        row["play"] = "https://example.com/p/farm"
    if kind == "time":
        row["elapsed_s"] = 1900
    if kind == "view":
        row["frames"].pop("portrait.jpg")
    if kind == "evidence":
        row["evidence"].pop("audio")
    with pytest.raises(ValueError):
        showcase.check_farm(doc)


@pytest.mark.parametrize("kind", ["answer", "round", "failed build", "panel", "judge", "brief"])
def test_cutaway_record_fails_closed(kind):
    doc = record("cutaway.json")
    if kind == "answer":
        doc["answers"].pop()
    if kind == "round":
        doc["judgements"].pop()
    if kind == "failed build":
        extra = copy.deepcopy(doc["judgements"][0])
        extra.update(prop="beehive", X="opus", Y="haiku")
        doc["judgements"].append(extra)
    if kind == "panel":
        doc["panel"].pop()
    if kind == "judge":
        doc["judges"][0] = "claude-fable-5-2"
    if kind == "brief":
        doc["answers"][-1]["prompt_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        showcase.check_cutaway(doc)


def test_pages_sit_under_models_and_link_their_data():
    pages = runpy.run_path("website/preview.py")["build_current"]()
    for name, data in (("farm", "farm.json"), ("props", "cutaway.json"), ("catalogue", "props.json")):
        html = pages[f"model/{name}/index.html"].decode()
        assert f'href="/model/{name}/" aria-current="page"' in html
        assert f'href="/data/{data}">JSON' in html and "style=" not in html
        assert f'href="/model/{name}/"' in pages["index.html"].decode()
    catalogue = pages["model/catalogue/index.html"].decode()
    assert catalogue.count("data-prop=") == 222
    # Every design names the model that made it.
    assert catalogue.count("By Claude Opus 5.6</small>") == catalogue.count('class="prop"') == 168
    assert catalogue.count('class="prop versus"') == 54
    assert catalogue.count('<figcaption class="by-opus">Claude Opus 5.6</figcaption>') == 54
    assert catalogue.count('<figcaption class="by-astra">GPT-6.3 Astra</figcaption>') == 54


@pytest.mark.parametrize("kind", ["unnamed", "dropped", "extra", "effort", "places", "part"])
def test_prop_comparison_fails_closed(kind):
    doc = record("props.json")
    pairs = showcase.compared(doc["props"])
    if kind == "unnamed":
        doc["props"][0]["model"] = ""
    if kind == "dropped":
        pairs[0].pop("astra")
    if kind == "extra":
        next(r for r in doc["props"] if "astra" not in r)["astra"] = pairs[0]["astra"]
    if kind == "effort":
        doc["models"]["astra"]["effort"] = "high"
    if kind == "places":
        pairs[0]["checks"]["fit"] = [1, 2]
    if kind == "part":
        pairs[0]["mats"][0][1] = ""
    with pytest.raises(ValueError):
        showcase.check_props(doc)
