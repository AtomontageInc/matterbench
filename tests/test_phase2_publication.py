"""Recheck the observed release records without trusting the latest live version."""

import csv
from pathlib import Path
import runpy

import pytest

api = runpy.run_path("phase2/publication.py")


def test_initial_town_release_includes_review_time():
    result = api["read_publications"]()
    first = result["e03", 1]
    assert first["vm"]["elapsed_s"] == pytest.approx(2272.5)
    assert first["three"]["after_creation_s"] == pytest.approx(519.8)
    assert first["vm"]["linked"] and first["three"]["linked"]
    assert all(v["elapsed_s"] > v["after_creation_s"] >= 0 for r in result.values() for v in r.values())


def test_altered_report_cannot_move_a_release_before_a_run(tmp_path):
    with Path("phase2/publication.csv").open(newline="", encoding="utf-8") as file:
        record = next(csv.DictReader(file))
    key = Path("results") / record["slot"] / f"{int(record['turn']):02d}" / record["arm"] / "result.json"
    dest = tmp_path / key
    dest.parent.mkdir(parents=True)
    dest.write_bytes((Path("phase2") / key).read_bytes())
    with (tmp_path / "publication.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, list(record))
        writer.writeheader()
        writer.writerow(dict(record, published_utc="2000-01-01T00:00:00Z"))
    with pytest.raises(ValueError, match="precedes"):
        api["read_publications"](tmp_path)
    dest.write_bytes(b"{}")
    with pytest.raises(ValueError, match="record changed"):
        api["read_publications"](tmp_path)
