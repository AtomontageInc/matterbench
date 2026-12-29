"""Reduce a trusted, local Milestone 0 study to numeric evidence and reviewed media.

The normal website build never imports the lab. Run offline verification there
first. This extraction is intentionally separate from deployment. Every output
still needs review, including inspection of the original images and movies.
"""

import argparse
import csv
import importlib
import io
import json
import math
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
from matterbench import hinge  # noqa: E402

HISTORY = "00df2cd6e990d48bae6deff08b0b13d2020ceb19b8371c87d8225103ecd53f73"
PROTOCOL = "6c0ef70aa20424816180df04525c41adc38fcc897a08d24aa5cea0d74db080ba"


def load_lab(root):
    """The source installation is local and trusted. Verify the frozen condition again."""
    hinge.read_file(root, "protocol.json", PROTOCOL)
    hinge.read_file(root / "evidence/instrument-v3", "checksums.json", HISTORY)
    sys.path.insert(0, str(root))
    review = importlib.import_module("review.verify")
    hinge.require(review.ROOT == root and review.INDEX_SHA256 == HISTORY, "Wrong instrument")
    review.check_history()
    review.audit_controls(review.ACCEPTED)
    review.check_engines()
    return review


def export_ticks(c, trace):
    """Project both bodies independently. Retain all measured plate/ring events."""
    refs = {k: c.reference_metres(v) for k, v in trace["before"]["parts"].items()}
    ids = {v["id"] for v in trace["before"]["parts"].values()}
    pivot = {p["part"]: p["pivot"] for p in trace["manifest"]["attachments"]}
    origins = {}
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(hinge.COLUMNS)
    for i, t in enumerate(trace["ticks"]):
        physics = {k: c.solver_pose(ref, t["physical"][k]) for k, ref in refs.items()}
        offsets, tilts, deviations, gaps = [], [], [], []
        for tag, sample in (("solver", physics), ("display", t)):
            plate, ring = sample["plate"], sample["ring"]
            pb, rb = c.axes(plate), c.axes(ring)
            pos, axes = origins.setdefault(tag, (plate["pos"], pb))
            offsets.append(math.dist(plate["pos"], pos))
            tilts.extend(c.angle(a, b) for a, b in zip(pb, axes, strict=True))
            deviations.extend((c.angle(rb[0], pb[0]), c.angle(c.direction(t["axis"]), c.times(pb[0], -1))))
            p = c.transformed(plate["pos"], pb, pivot["plate"])
            r = c.transformed(ring["pos"], rb, pivot["ring"])
            gaps.extend((math.dist(p, r), math.dist(r, t["anchor"]), math.dist(p, t["otherAnchor"])))
        front = c.axes(physics["plate"])[2]
        down = c.axes(physics["plate"])[1]
        arm = c.axes(physics["ring"])[1]
        events = [hit for hit in c.array(t["events"]) if {hit["a"], hit["b"]} == ids]
        c.need(len(events) <= 1, "Multiple pair events in one tick need a new export schema")
        event = events[0] if events else {}
        row = [
            i - c.INPUT["rest_ticks"],
            int(t["held"]),
            t["speed"],
            t["force"],
            c.dot(arm, front),
            c.dot(arm, down),
            c.angle_between_frames(pb, rb),
            t["twist"],
            1000 * max(offsets),
            max(tilts),
            1000 * max(gaps),
            max(deviations),
            int(t["intact"]),
            int(bool(events)),
            event.get("speed", 0),
            event.get("impulse", 0),
        ]
        c.need(all(type(x) in (float, int) and math.isfinite(x) for x in row), "Non-numeric record")
        writer.writerow(row)
    return out.getvalue().encode("ascii")


def validate_projection(c, original, trace, rows):
    """Check that the offline, reduced result agrees with the full evaluator."""
    expected = c.score(trace, original["required_deg"])
    c.need(original == expected and expected["status"] in ("pass", "fail"), "No verified result")
    value = hinge.recheck(rows, original["required_deg"])
    hit = original["strike"]
    c.need(
        value
        == {
            "status": original["status"],
            "faults": original["faults"],
            "peak_deg": round(original["peak_deg"], 6),
            "plateau_deg": round(original["plateau_deg"], 6),
            "finish_deg": round(original["final_error_deg"], 6),
            "max_gap_mm": round(original["max_gap_m"] * 1000, 6),
            "held_ticks": original["held_ticks"],
            "ticks": original["ticks"],
            "strike_tick": hit["frame"] - trace["ticks"][0]["frame"] - c.INPUT["rest_ticks"]
            if hit
            else None,
            "speed_m_s": round(hit["speed"], 6) if hit else None,
            "impulse_ns": round(hit["impulse"], 6) if hit else None,
        },
        "Reduced motion measurements differ from the original decision",
    )
    return value


def project(case, slug, kind, output, media=True, original_views=None):
    """Keep local paths, editor IDs, provider events and original traces out of the public record."""
    from m0 import checks as c
    from m0.audit import check_clip, check_views
    from m0.pins import sha
    from review.traceplot import movie
    from review.verify import check_timestamps

    c.need(slug.isascii() and slug.replace("-", "").isalnum() and slug.islower(), "Unexpected case name")
    trace = c.read(case / "trace.json")
    original = c.read(case / "verdict.json")
    content = export_ticks(c, trace)
    if kind == "playback":
        c.need(
            c.score(trace, 60)
            == original
            == {
                "status": "unverified",
                "reason": "unexpected body origin",
                "required_deg": 60,
            },
            "An exploratory playback cannot replace the original",
        )
        values = hinge.describe_playback(hinge.decode_csv(content))
    else:
        values = validate_projection(c, original, trace, hinge.decode_csv(content))
    name = output / slug
    with name.with_suffix(".csv").open("xb") as f:
        f.write(content)
    public = dict(
        id=slug,
        kind=kind,
        target=original["required_deg"],
        density=trace["density"],
        measurement=values,
        trace_sha256=sha(case / "trace.json"),
        csv_sha256=hinge.digest(content),
    )
    if media:
        check_clip(case)
        # The unchanged challenge reuses the saved body and stills. Its input,
        # solver observations and film come from a separate press and release.
        subject = case
        if case.name == "unchanged60" and kind == "control":
            subject = case.parent / "known60"
            public["shared_views"] = "reference-60"
        check_views(subject)
        media_dir = output / "media" / slug
        media_dir.mkdir(parents=True, exist_ok=False)
        files = {}
        for angle in c.PLAN["camera"]:
            path = angle + ".jpg"
            source_views = original_views or subject / "views"
            if original_views:
                receipt = c.read(source_views / (angle + ".json"))
                c.need(
                    receipt["pose"] == c.PLAN["camera"][angle] and receipt["wait_s"] >= 2,
                    "Different camera or unsettled frame",
                )
                for role, folder in (("first", "warmup"), ("settled", ".")):
                    c.need(sha(source_views / folder / path) == receipt[role]["sha256"], "View changed")
            image = (source_views / path).read_bytes()
            c.need(image.startswith(b"\xff\xd8") and len(image) < 2_000_000, "Unexpected still")
            (media_dir / path).write_bytes(image)
            files[path] = hinge.digest(image)
        recording = media_dir / "motion.mp4"
        if kind == "playback":
            # Disable B-frame reordering to preserve the long final interval in this
            # variable-frame-rate recording. Verify every decoded timestamp below.
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-nostdin",
                    "-n",
                    "-i",
                    str(case / "clip/player.webm"),
                    "-map",
                    "0:v:0",
                    "-an",
                    "-fps_mode",
                    "passthrough",
                    "-enc_time_base",
                    "demux",
                    "-c:v",
                    "libx264",
                    "-bf",
                    "0",
                    "-pix_fmt",
                    "yuv420p",
                    "-threads",
                    "3",
                    "-crf",
                    "15",
                    "-preset",
                    "fast",
                    "-movflags",
                    "+faststart",
                    "-map_metadata",
                    "-1",
                    str(recording),
                ],
                check=True,
                timeout=100,
            )
            info = json.loads(
                subprocess.check_output(
                    [
                        "ffprobe",
                        "-v",
                        "error",
                        "-show_entries",
                        "stream=codec_name,codec_type,width,height,nb_frames,duration",
                        "-of",
                        "json",
                        str(recording),
                    ]
                )
            )
            (stream,) = info["streams"]
            original_clip = c.read(case / "clip/capture.json")
            c.need(
                stream["codec_name"] == "h264"
                and stream["codec_type"] == "video"
                and (stream["width"], stream["height"]) == (1280, 720)
                and int(stream["nb_frames"]) == original_clip["samples"]
                and abs(float(stream["duration"]) - original_clip["duration_s"]) < 0.25,
                "Playback mismatch",
            )
        else:
            movie(case, recording)
        check_timestamps(recording, case)
        files[recording.name] = sha(recording)
        public["media"] = files
    return public


def original_delivery(study):
    """Match this allocation to the entire sealed request, including the phone and native paragraphs."""
    from m0.checks import read, need
    from m0.pins import sha, ROOT
    from review.trial import verify_seal

    folder = study / "deliveries/original"
    requests = ROOT / "review/requests"
    for path in (folder, requests):
        verify_seal(path)
    condition = read(study / "condition.json")
    receipt = read(folder / "receipt.json")
    need(
        sha(study / "condition.json")
        == receipt["condition_sha256"]
        == "85e1635e754a35ac348f0ea1b3fc8ee94a8db1191355310a648e3e6fd63a89bf",
        "Incorrect condition",
    )
    need(sha(requests / "checksums.json") == condition["inputs_sha256"], "Different request set")
    need(
        sha(requests / "original.txt")
        == sha(folder / "brief.txt")
        == receipt["brief_sha256"]
        == "6af6565a8165d251e42b629e8aff80c6ee8e2bf3396c098a7cb918db719ce2cc",
        "Different creator brief",
    )
    need(
        sha(folder / "Hinge Recipe.lua")
        == receipt["sha256"]
        == "f543900cdce44e3d2d1230a95dc20f156783d6c0d141d22dc1b7d0fd175a9322",
        "Different delivered recipe",
    )
    need(
        sha(folder / "checksums.json")
        == "d1beafd71f31c5a059d33314415e71952e73381b48c9bf266f2235e6c0a18394",
        "Different delivery seal",
    )
    need(
        receipt["stage"] == "original"
        and receipt["status"] == "delivered"
        and receipt["attempt"] == 1
        and receipt["exit"] == 0
        and receipt["cost"] is None,
        "Different attempt",
    )
    need(
        all(receipt[k] == condition[k] for k in ("model", "effort", "harness", "workspace", "common"))
        and receipt["common"] == read(ROOT / "evidence/engines/shared-inputs.json"),
        "Unmatched creator",
    )
    need(
        condition["pinned_at"]
        <= receipt["start"]
        <= receipt["end"]
        <= receipt["start"] + condition["timeout_s"],
        "Invalid chronology",
    )
    return (folder / "Hinge Recipe.lua").read_text()


def initial_trial(study, out):
    """Verify the sealed origin stop and a separate, unscored action on the same bodies."""
    from m0 import checks as c, live
    from m0.audit import check_clip
    from m0.pins import sha
    from review.trial import verify_seal

    original = study / "original"
    main = original / "main"
    playback = study / "supplement-01"
    case = playback / "main"
    source = original_delivery(study)
    condition = c.read(study / "condition.json")
    receipt = c.read(study / "deliveries/original/receipt.json")
    c.need(
        sha(study / "condition.json") == "85e1635e754a35ac348f0ea1b3fc8ee94a8db1191355310a648e3e6fd63a89bf",
        "Changed creator condition",
    )
    for folder in (original, playback):
        verify_seal(folder)
        c.need(c.read(folder / "frozen.json") == live.freeze(), "Implementation drift")
    for rel, text in live.scripts_for({"original": source}).items():
        c.need((original / "sources" / rel).read_bytes() == text.encode(), "Source drift")
    c.need(sha(main / "artifacts/MB0/original/Hinge Recipe.lua") == receipt["sha256"], "Different recipe")
    meta = c.read(original / "summary.json")
    diagnostic = c.read(playback / "summary.json")
    c.need(
        meta["control_sha256"]
        == condition["control_sha256"]
        == sha(study.parent / "controls-08/checksums.json")
        and meta["delivery_sha256"] == sha(study / "deliveries/original/checksums.json"),
        "Wrong controls or delivery",
    )
    c.need(
        meta["blocker"] == "unexpected body origin" and not meta["cases"] and not (study / "edit").exists(),
        "Unexpected outcome or later edit",
    )
    c.need(
        diagnostic["original_sha256"] == sha(original / "checksums.json")
        and receipt["end"] <= meta["start"] <= meta["end"] <= diagnostic["start"] <= diagnostic["end"]
        and diagnostic["script_sha256"] == sha(playback / "playback.py"),
        "Different playback history",
    )

    def ops(folder):
        return [c.decode(line) for line in (folder / "operations.jsonl").read_text().splitlines()]

    for folder, count in ((original, 0), (playback, 1)):
        events = ops(folder)
        c.need(
            all(r["exit"] == 0 and r["step"] == i for i, r in enumerate(events, 1))
            and sum(r["operation"] == "client.hold" for r in events) == count,
            "Unexpected input history",
        )
    check_clip(case, ops(playback))
    snapshot = c.read(main / "inspection.json")
    spec = c.read(main / "manifest.json")
    try:
        c.bind(snapshot, spec, 128)
    except c.Unverified as e:
        c.need(str(e) == meta["blocker"], "Different initial stop")
    else:
        raise ValueError("Initial preflight no longer reproduces")
    trace = c.read(case / "trace.json")
    c.need(
        trace["manifest"] == spec
        and trace["density"] == 128
        and trace["protocol_sha256"] == PROTOCOL
        and trace["client"] == c.read(case / "input.json")
        and trace["state"] == "complete",
        "Playback drift",
    )
    ticks = [c.decode(line) for line in (case / "ticks.jsonl").read_text().splitlines()]
    c.need(
        ticks == trace["ticks"]
        and all(
            t["frame"] == ticks[0]["frame"] + i
            and t["update"] == ticks[0]["update"] + i
            and t["bodies"]
            and t["resets"] == ticks[0]["resets"]
            for i, t in enumerate(ticks)
        ),
        "Incomplete physical observation",
    )
    c.input_window(trace, ticks, c.runtime(snapshot["runtime"]))
    for key in ("plate", "ring"):
        body = snapshot["parts"][key]
        c.need(
            body["saved"]
            and body["voxels"]
            and body["editable"]
            and body["meshCount"] == 0
            and body["blocks"] > 0
            and body["collisionLeaves"] > 0
            and body["vpm"] == 128
            and body["anchored"] == (key == "plate"),
            "Unverified construction",
        )
        for frame in ("before", "after"):
            c.need(
                all(
                    trace[frame]["parts"][key][k] == body[k]
                    for k in ("id", "version", "asset", "vpm", "blocks", "reference")
                ),
                "Changed body",
            )
    parts, _, _ = c.manifest(spec)
    observed = snapshot["parts"]["ring"]["pos"]
    expected = c.plus(c.ORIGIN, parts["ring"]["position"])
    offset = math.dist(observed, expected)
    c.need(offset > c.T["attachment_m"], "Missing origin offset")
    slug = "astra-63-playback"
    record = project(case, slug, "playback", out, original_views=main / "failure-views")
    run = dict(
        id="astra-63",
        status="unverified",
        playback=slug,
        model_id=condition["model"],
        seconds=round(receipt["end"] - receipt["start"], 3),
        cost=None,
        setup=dict(
            model="GPT-6.3 Astra",
            harness="Codex CLI 0.180.0",
            platform="Virtual Matter 80",
            effort="Extra high",
            instructions="Hinge guide 1.1",
            task="Octopus knocker · 60°",
            brief=receipt["brief_sha256"],
            player="WebAssembly 80.0.21332",
            evaluator=PROTOCOL,
            density="128 voxels/m",
            start="Empty scene + shared player",
            input="Hold K for 1.60 s, then release",
            budget="35 minutes · 1 attempt",
        ),
        origin=dict(observed_m=observed, expected_m=list(expected), offset_mm=round(1000 * offset, 6)),
        note="The ring settled off vertical. Its origin was 32.8 mm from the expected position. The limit was 6 mm.",
        edit="skipped",
        source_sha256=receipt["sha256"],
        condition_sha256=receipt["condition_sha256"],
        original_sha256=sha(original / "checksums.json"),
        playback_sha256=sha(playback / "checksums.json"),
    )
    return run, record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--creator", action="store_true")
    parser.add_argument("--clients", action="store_true")
    args = parser.parse_args()
    base = args.lab.resolve()
    out = args.output.resolve()
    hinge.require(not out.is_relative_to(base), "Extract outside the private lab")
    review = load_lab(base)
    review.replay(review.COARSE, review.ACCEPTED)
    out.mkdir(parents=True, exist_ok=False)
    if args.clients:
        from clients import extract_clients

        run = json.loads((HERE / "data/study.json").read_bytes())["runs"][0]
        report = extract_clients(review.RUNS, run)
        (out / "clients.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
        return
    if args.creator:
        run, record = initial_trial(review.RUNS / "creator-01", out)
        (out / "creator.json").write_text(
            json.dumps({"run": run, "record": record}, indent=2, allow_nan=False) + "\n"
        )
        print("Reproduced original stop. Verified separate playback and two original views.")
        return
    records = []
    for key, name in (
        ("known60", "reference-60"),
        ("unchanged60", "unchanged-60"),
        ("known35", "reference-35"),
        ("frozen35", "locked-35"),
    ):
        records.append(project(review.ACCEPTED / key, name, "control", out))
    for angle in (60, 35):
        records.append(project(review.COARSE / f"hinge{angle}", f"coarse-{angle}", "density", out))
    for number, name, expected, reason in (
        ("01", "reload-35", "known35", "ok"),
        ("02", "reload-locked", "frozen35", "cannot_lift"),
    ):
        review.check_restore(True, number, expected, 35, reason)
        records.append(project(review.RUNS / f"restore-{number}", name, "reload", out, media=False))
    (out / "controls.json").write_text(json.dumps(records, indent=2, allow_nan=False) + "\n")
    print(
        f"Matched {len(records)} traces to the full instrument. Inspect the media in {out} before publishing."
    )


if __name__ == "__main__":
    os.umask(0o077)
    main()
