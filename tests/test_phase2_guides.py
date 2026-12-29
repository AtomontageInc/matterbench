"""Distinguish a guide receipt, an unused tool, a failed request and a control."""

from copy import deepcopy
import json
from pathlib import Path
import runpy

import pytest

api = runpy.run_path("phase2/families.py")
web = runpy.run_path("website/pages.py")


def sample(slot="v02", arm="vm"):
    return json.loads(Path(f"phase2/results/{slot}/01/{arm}/result.json").read_bytes())


def test_guide_log_is_per_request_and_never_appears_in_a_control():
    info = api["data"]()
    requests = info["scene_requests"]
    assert all("guide_log" not in t for t in info["trials"])
    assert any(r["skill_available"] for r in requests)
    for r in requests:
        if not r["skill_available"]:
            assert "guide_log" not in r
            continue
        assert r["trial_id"] in {"v02-vm", "l03-vm", "e05-vm"}
        events = r["guide_log"]
        assert sum(event["received"] for event in events) == r["skill_reads"]
        assert len(events) == r["lookup_errors"] + r["skill_reads"]
        original = json.loads(Path(r["record"].lstrip("/")).read_bytes())
        assert events == original["amendment"]["skill_reads"]


def test_receipts_exclude_unreviewed_fields_and_invalid_numbers():
    r = sample()
    raw = r["amendment"]["skill_reads"][0]
    raw["arbitrary"] = "internal"
    log = api["guide_log"](r)
    assert set(log[0]) == {"topic", "elapsed_s", "duration_s", "received"}
    for bad in (-1, float("inf"), float("nan"), True, "20"):
        for key in ("elapsed_s", "duration_s"):
            changed = deepcopy(r)
            changed["amendment"]["skill_reads"][0][key] = bad
            with pytest.raises(ValueError):
                api["guide_log"](changed)
    with pytest.raises(ValueError, match="count"):
        api["guide_log"](dict(r, session=dict(r["session"], tools={"skill": 0})))
    raw["topic"] = "../admin"
    with pytest.raises(ValueError, match="topic"):
        api["guide_log"](r)


def test_lookup_summary_counts_index_separately_and_keeps_failures():
    info = api["data"]()
    row = next(r for r in info["scene_requests"] if r["trial_id"] == "v02-vm")
    assert [a["topic"] for a in row["guide_log"]] == ["index", "lua-authoring/05"]
    section = web["benchmarks"]["guide_use"]
    html = section(info, web["words"])
    assert 'id="guide-use"' in html
    assert "Voxel editing" in html and "12.18 s" in html and "15.62 s" in html
    assert 'data-guide-id="v02-vm"' in html and 'data-guide-id="l03-vm"' in html
    assert 'data-guide-id="v03-vm"' not in html and 'data-guide-id="l02-vm"' not in html
    assert 'href="/phase2/results/v02/01/vm/result.json"' in html
    assert 'href="/phase2/results/v02/#stage-1"' in html
    assert 'href="/phase2/results/v02/01/vm/activity.csv"' in html
    example = dict(row, guide_log=[], skill_reads=0)
    assert "No lookup" in section({"scene_requests": [example]}, web["words"])
    event = dict(row["guide_log"][0], topic=None, received=False)
    example = dict(example, guide_log=[event], lookup_errors=1)
    failure = section({"scene_requests": [example]}, web["words"])
    assert "Failed" in failure and "No lookup" not in failure
    assert section({"scene_requests": []}, web["words"]) == ""


def test_only_pairs_with_index_access_link_to_the_log():
    html, _ = runpy.run_path("website/preview.py")["build"]()
    link = b'href="/phase2/benchmarks/iterated-scene/#guide-use"'
    for pair in api["SLOTS"]:
        page = html.get(f"phase2/results/{pair}/index.html")
        if page is not None:
            assert page.count(link) == int(pair in {"l03", "v02", "e05"})


def test_guide_links_land_on_the_specific_request():
    pages, _ = runpy.run_path("website/preview.py")["build"]()
    scene = pages["phase2/benchmarks/iterated-scene/index.html"].decode()
    rows = [r for r in api["data"]()["scene_requests"] if r["trial_id"].endswith("-vm")]
    assert sum(r["skill_available"] for r in rows) >= 3
    for r in rows:
        slot, turn = r["comparison"], r["turn"]
        target = f"guide-{slot}-{turn}"
        expected = int(r["skill_available"])
        entry = pages[f"phase2/results/{slot}/index.html"].decode()
        assert entry.count(f'href="/phase2/benchmarks/iterated-scene/#{target}"') == expected
        assert scene.count(f'id="{target}"') == expected
