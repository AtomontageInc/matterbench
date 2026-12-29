"""An explicit, reviewed additional set of images can accompany authored voxel studies."""

import json
import runpy

import pytest

from matterfactory import log_site
from matterfactory.design import Invalid, digest
from matterfactory.library import Library


@pytest.fixture
def study(tmp_path):
    image = tmp_path / "Review/Native/fort-front.png"
    image.parent.mkdir(parents=True)
    from PIL import Image

    Image.new("RGB", (72, 44), "blue").save(image)
    drawing = tmp_path / "Review/Images/fort-section.jpg"
    drawing.parent.mkdir(parents=True)
    Image.new("RGB", (72, 44), "blue").save(drawing)
    record = {
        "id": 80001,
        "at": "2026-12-27T05:30:01Z",
        "baked": "2026-12-27T05:00:00Z",
        "name": "Gatehouse",
        "description": "A tall keep.",
        "brief": "Make the gate usable.",
        "model": "Test model",
        "mode": "Raise the gate",
        "keywords": ["castle"],
        "moving": 7,
        "parts": 20,
        "brushes": 900,
        "size": [3.1, 4, 5],
        "materials": ["stone"],
        "proof": "The gate rose three metres.",
        "tuning": "Change the number of towers.",
        "views": [
            {
                "id": k,
                "kind": "capture" if k in {"front", "action"} else "drawing",
                "path": str(src.relative_to(tmp_path)),
                "sha": digest(src.read_bytes()),
                "caption": k,
            }
            for k, src in (("front", image), ("action", image), ("section", drawing), ("back", drawing))
        ],
    }
    return Library(tmp_path / "workshop"), record, tmp_path / "picks.json"


def export(study):
    lib, row, manifest = study
    manifest.write_text(json.dumps({"version": 1, "items": [row]}))
    out = manifest.parent / "release"
    log_site.build_log(lib, out, library=True, studies=manifest)
    return out


def test_study_is_an_explicit_addition(study, monkeypatch):
    lib, row, _ = study
    monkeypatch.setattr(log_site.shutil, "which", lambda command: command)

    def sample(self, path, width, quality, expected=None):
        assert expected == digest(path.read_bytes())
        key = digest(str(width))[:24]
        from PIL import Image

        with Image.open(path) as src:
            src.save(self.path / (key + ".webp"))
        return key

    monkeypatch.setattr(log_site.Pictures, "add", sample)
    default = log_site.build_log(lib, lib.home / "example", library=True)
    assert default["props"] == 0
    out = export(study)
    checker = runpy.run_path("scripts/check_factory_log.py")
    log, files = checker["audit"](out)
    assert log["current"] == [80001] and lib.editions() == []
    (event,) = log["events"]
    assert event["author"] == "codex" and event["status"] == "built"
    assert event["model"] == row["model"] and len(event["study"]["views"]) == 4
    assert "Review/" not in json.dumps(log) and not any(p.endswith(".png") for p in files)
    event["study"]["views"][0]["path"] = "secret"
    with pytest.raises(ValueError):
        checker["check_fields"](log)


@pytest.mark.parametrize(
    "problem", ["private", "link", "collision", "extra", "hash", "source", "missing", "size", "date"]
)
def test_failed_study_selection_does_not_publish(study, problem, monkeypatch):
    lib, row, manifest = study
    monkeypatch.setattr(log_site.shutil, "which", lambda command: command)
    monkeypatch.setattr(log_site.Pictures, "add", lambda self, *args, **kw: "a" * 24)
    shot = row["views"][0]
    if problem == "private":
        row["brief"] = "Keep /Users/example out"
    elif problem == "link":
        link = manifest.parent / "Review/Native/other.png"
        link.symlink_to(manifest.parent / shot["path"])
        shot["path"] = "Review/Native/other.png"
    elif problem == "collision":
        row["views"][1]["id"] = "front"
    elif problem == "extra":
        row["url"] = "omit"
    elif problem == "hash":
        shot["sha"] = digest("different")
    elif problem == "source":
        shot["path"] = "../secret.lua"
    elif problem == "missing":
        row["views"].pop()
    elif problem == "size":
        row["size"] = [0, 5, 6]
    elif problem == "date":
        row["at"] = "2020-12-01T04:30:00Z"
    with pytest.raises(Invalid):
        export(study)
    assert not (manifest.parent / "release").exists()


@pytest.mark.parametrize("detail", [128, 256, 512, 1024, 2048])
def test_density_guide_survives_review_and_excludes_private_data(study, monkeypatch, detail):
    _, row, _ = study
    monkeypatch.setattr(log_site.shutil, "which", lambda command: command)
    monkeypatch.setattr(log_site.Pictures, "add", lambda self, *args, **kw: "a" * 24)
    row["parts"], row["moving"] = 3, 2
    guide = row["resolution"] = {
        "defaultVpm": 64,
        "note": "Reserve extra detail for the controls.",
        "groups": [
            {"label": "Chassis", "vpm": 64, "parts": [["Shell", 128]]},
            {"label": "Controls", "vpm": detail, "parts": [["Knob", detail], ["Pointer", 128]]},
        ],
        "layouts": [
            {"label": "Full", "detail": "Two pivots", "objects": 3, "moving": 2},
            {"label": "Simple", "detail": "Joined pointer", "objects": 2, "moving": 1},
        ],
    }
    out = export(study)
    payload = json.loads((out / "records.js").read_text().removeprefix("const FactoryLog = ")[:-2])
    checker = runpy.run_path("scripts/check_factory_log.py")["check_fields"]
    checker(payload)
    published = payload["events"][0]["study"]["resolution"]
    assert guide == published
    published["groups"][1]["script"] = "private"
    with pytest.raises(ValueError):
        checker(payload)


@pytest.mark.parametrize(
    "problem",
    [
        "duplicate",
        "absent",
        "missing",
        "base",
        "vpm",
        "original",
        "field",
        "text",
        "counts",
        "extra",
        "type",
    ],
)
def test_density_guide_rejects_ambiguous_or_unreviewed_content(study, problem):
    _, row, _ = study
    row["parts"], row["moving"] = 2, 1
    group = {"label": "Shell", "vpm": 64, "parts": [["Skin", 64], ["Latch", 128]]}
    layout = {"label": "Original", "detail": "Single pivot", "objects": 2, "moving": 1}
    guide = row["resolution"] = {
        "defaultVpm": 64,
        "note": "At recipe size.",
        "groups": [group],
        "layouts": [layout],
    }
    if problem == "duplicate":
        group["parts"][1][0] = "Skin"
    elif problem == "absent":
        group["parts"].pop()
    elif problem == "missing":
        del guide["note"]
    elif problem == "base":
        guide["defaultVpm"] = 128
    elif problem == "vpm":
        group["vpm"] = 80
    elif problem == "original":
        group["parts"][0][1] = True
    elif problem == "field":
        group["file"] = "local.lua"
    elif problem == "text":
        group["parts"][0][0] = "/Users/example"
    elif problem == "counts":
        layout["objects"] = 1
    elif problem == "extra":
        layout["url"] = "private"
    elif problem == "type":
        guide["groups"] = None
    with pytest.raises(Invalid):
        export(study)
