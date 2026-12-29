"""Verify the original creator phone and desktop controls as play checks."""

import math
from pathlib import Path


def read_mobile(runs, mode):
    from m0.checks import read, decode, need, Unverified
    from m0.pins import sha
    from review.trial import verify_seal
    from review.phone_audit import audit_phone

    path = runs / f"creator01-{mode}"
    verify_seal(path)
    trace = [decode(line) for line in (path / "trace.jsonl").read_text().splitlines()]
    clients = {t["tag"]: t["client"] for t in trace if "client" in t}
    servers = {t["tag"]: t["server"] for t in trace if "server" in t}
    if mode == "desktop":
        result = read(path / "results.json")
        need(
            result["reset"] and result["overview"] and result["walk_m"] > 0.05 and result["turn_deg"] > 1,
            "Camera failure",
        )
        need(all(e["trusted"] for e in read(path / "events.json")), "Untrusted event")
        for key in ("mouse", "key"):
            control = result["controls"][key]
            need(
                control["owner"] == result["player"]
                and control["held"]
                and control["released"]
                and control["raised"] == servers[key + ".held"]["angle"]
                and control["release"] == servers[key + ".released"]["angle"]
                and not servers[key + ".released"]["owner"]
                and abs(control["release"]) > 3,
                "Unexpected desktop response",
            )
        return {
            "evidence_sha256": sha(path / "checksums.json"),
            "camera_reset": True,
            "overview": True,
            "walk_m": round(result["walk_m"], 4),
            "turn_deg": round(result["turn_deg"], 4),
            "input": {
                k: [round(servers[k + ".held"]["angle"], 5), round(servers[k + ".released"]["angle"], 5)]
                for k in ("key", "mouse")
            },
        }
    try:
        # The frozen audit checks gesture, viewport, independent fingers, reset,
        # overview and lift ownership before the combined release + rest check.
        audit_phone(path)
    except Unverified as exc:
        need(str(exc) == "release not observed", "Different phone result")
    else:
        raise ValueError("Unexpected phone result")
    a, b = clients["two"], clients["two-again"]
    held = servers["raised.server"]
    returned = servers["lift-up.server"]
    need(
        held["owner"] == clients["raised"]["id"]
        and not returned["owner"]
        and not clients["lift-up"]["lift"]
        and abs(returned["angle"]) > 3,
        "Wrong release failure",
    )
    times = {t["tag"]: t["t_s"] for t in trace}
    need(times["settled.screenshot"] - times["first-ready.screenshot"] >= 2, "Unsettled")
    for key, stamp in zip(
        ("walk-look", "reset-up", "view-up", "lift-up", "home-up"),
        [r["t_s"] for r in trace if r["tag"] == "cdp" and r["type"] == "touchEnd"],
        strict=True,
    ):
        need(times[key + ".screenshot"] - stamp >= 2, "Unsettled camera")
    return {
        "evidence_sha256": sha(path / "checksums.json"),
        "camera_reset": True,
        "overview": True,
        "walk_m": round(math.dist(a["eye"], b["eye"]), 4),
        "turn_deg": round(abs(a["yaw"] - b["yaw"]), 4),
        "input": {"touch": [round(held["angle"], 5), round(returned["angle"], 5)]},
        "viewport": clients["ready"]["viewport"],
        "touch_events": len(read(path / "touch-events.json")),
    }


def extract_clients(runs: Path, run):
    return dict(
        original_sha256=run["original_sha256"],
        viewport=[1280, 720],
        controls={k: read_mobile(runs, k) for k in ("portrait", "landscape", "desktop")},
    )
