import pytest
from matterbench.reviews import analyse, ingest, design, validate_scores
from matterbench.core import write


def test_balancing():
    order = design(["a", "b", "c", "d"], 23)
    assert len(order) == len(set(tuple(v) for v in order)) == 12
    assert all([b, a] in order for a, b in order)
    assert order == design(["d", "a", "b", "c"], 23)
    with pytest.raises(ValueError):
        design(["a", "a"], 23)


def test_calibration_and_bias(tmp_path):
    key = {"form": {"id": "x", "rounds": 2, "rubric": ["detail"]}, "order": [["a", "b"], ["b", "a"]]}
    write(tmp_path / "key.json", key)

    def answer(name, choices):
        return {
            "id": "x",
            "grader": name,
            "version": "test",
            "votes": [{"A": {"detail": 2}, "B": {"detail": 3}, "winner": c} for c in choices],
        }

    assert analyse(tmp_path)["human_ai_exact_agreement"] is None
    ingest(tmp_path, answer("one", "AB"))
    ingest(tmp_path, answer("two", "AB"), "ai")
    ingest(tmp_path, answer("biased", "AA"))
    stats = analyse(tmp_path)
    assert stats["human_ai_exact_agreement"] == 1 and stats["matched_pairs"] == 1
    assert stats["inconsistent_pairs"] == {"human-biased": 1}
    assert stats["elo"]["ai"]["a"] > 1500 and stats["elo"]["human"]["a"] > 1500
    with pytest.raises(ValueError):
        ingest(tmp_path, answer("one", "AB"))
    with pytest.raises(ValueError):
        ingest(tmp_path, answer("three", "B"))
    for bad in ({"detail": True}, {"detail": 6}, {"wrong": 3}):
        with pytest.raises(ValueError):
            validate_scores(bad, ["detail"])


def test_versions_hide_identity_and_stop_the_brief_at_the_later_turn(checkout):
    from PIL import Image
    from matterbench.core import read, digest
    from matterbench.reviews import blind

    run = "exp-demo-001-t0001"
    base = checkout / "runs/exp-demo-001" / run
    task = read("tasks/evolving.json")
    write(base / "task.json", task)
    steps = []
    for n in range(1, 4):
        folder = base / "steps" / f"{n:02}" / "attempt-1" / "screenshots"
        folder.mkdir(parents=True)
        Image.new("RGB", (30, 24), (n * 50, 0, 45)).save(folder / "overview.png")
        steps.append({"turn": n, "attempts": 1, "source_sha256": digest(n)})
    write(base / "result.json", {"configuration": {"task_sha256": digest(task)}, "steps": steps})
    root = blind([run], 41, turns=[1, 2])
    key = read(root / "key.json")
    form = (root / "blind/index.html").read_text()
    assert run not in form and key["order"][0] == key["order"][1][::-1]
    assert set(key["snapshots"]) == {run + "@1", run + "@2"}
    assert key["form"]["brief"] == "\n".join(t["prompt"] for t in task["turns"][:2])
    assert task["turns"][2]["prompt"] not in form
    assert len(key["captures"]) == 4 and len(set(key["captures"].values())) == 2
    assert not (root / "votes").exists()
    for turns in ([1], [1, 1], [2, 1], [0, 2], [1, 4], [1, 2, 3]):
        with pytest.raises(ValueError):
            blind([run], 41, turns=turns)
    with pytest.raises(ValueError):
        blind([run, run], 41, turns=[1, 2])


def test_review_archived_town_skips_failed_views(checkout):
    from pathlib import Path
    from matterbench.core import read
    from matterbench.reviews import blind

    archive = Path(__file__).resolve().parents[1] / "examples/exp-08f58e769998-001.zip"
    if not archive.exists():
        pytest.skip("Optional archived sequences unavailable in a source-only ZIP")
    first = archive.stem + "-t0001"
    root = blind([first], 7, archive=archive, turns=[9, 10])
    key = read(root / "key.json")
    assert set(key["form"]["views"]) == {"overview", "ground", "night"}
    assert first not in (root / "blind/index.html").read_text()
    assert len(key["captures"]) == 12
    images = key["captures"]
    assert images["0-A-night.png"] == images["1-B-night.png"]
    with pytest.raises(ValueError, match="overview"):
        blind([archive.stem + "-t0002"], 7, archive=archive, turns=[9, 10])
    with pytest.raises(ValueError, match="absent"):
        blind(["missing"], 7, archive=archive, turns=[9, 10])
