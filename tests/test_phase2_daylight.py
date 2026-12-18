"""Inputs and engine readings must independently support claims about night lighting."""

import hashlib
import runpy

import pytest

api = runpy.run_path("phase2/audit_daylight.py")


def scene(layout="landscape", metric="sunlight"):
    traces = []
    samples = []
    hashes = {}
    keyboard = layout == "desktop"
    for i, label in enumerate(api["STEPS"]):
        step = f"{layout}-light-{label}"
        if label == "day":
            actions = []
        elif label == "walk":
            actions = (
                [dict(op="down", key="w"), dict(op="wait", ms=2000), dict(op="up", key="w")]
                if keyboard
                else [dict(op="swipe", x=55, y=100, to_x=55, to_y=40)]
            )
        elif keyboard:
            actions = [dict(op="press", key="r" if label == "reset" else "n")]
        else:
            actions = [dict(op="tap", x=4 if label == "reset" else 5, y=42)]
        eyes = dict(x=0, y=1.6, z=8 if i in (4, 5) else 0, yaw=0, pitch=0)
        frame = step + ".jpg"
        digest = hashlib.sha256(frame.encode()).hexdigest()
        hashes[frame] = digest
        dark = i in (1, 3, 4)
        light = dict(night=int(dark), sunlight=0.25 if dark else 4, sum_intensity=22 if dark else 0)
        traces.append(
            dict(
                step=step,
                reading=eyes.copy(),
                frame=frame,
                sha256=digest,
                elapsed=i * 4,
                args=dict(actions=actions),
            )
        )
        samples.append(
            dict(
                label=label,
                frame=frame,
                sha256=digest,
                eye=eyes,
                size=[320, 180],
                regions=api["rectangles"](320, 180),
                lighting=light,
                mean_8bit=([43] * 4 if dark else [151] * 4),
            )
        )
    return traces, dict(layout=layout, samples=samples, metric=metric), layout, hashes


@pytest.mark.parametrize("layout", ["portrait", "landscape", "desktop"])
@pytest.mark.parametrize("metric", ["sunlight", "sum_intensity"])
def test_source_and_held_position(layout, metric):
    info = api["measure"](*scene(layout, metric))
    assert info["initial_light_change"] and info["second_light_change"]
    assert info["mode_responded"] and info["switch_targets_match"]
    assert info["reset_error_m"] == info["fixed_camera_shift_m"] == info["turn_delta"] == 0
    assert info["walked_m"] == 8 and not info["images_checked"]


def test_dark_image_and_switch_label_do_not_imply_illumination():
    args = scene()
    for sample in args[1]["samples"]:
        sample["lighting"]["sunlight"] = 4
    info = api["measure"](*args)
    assert info["mode_responded"] and info["central"][:3] == [151, 43, 151]
    assert not info["initial_light_change"] and not info["second_light_change"]


def test_moved_camera_or_missed_control_is_visible():
    args = scene()
    args[0][1]["reading"]["z"] = args[1]["samples"][1]["eye"]["z"] = 2
    args[0][2]["args"]["actions"][0]["x"] += 4
    args[1]["samples"][2]["lighting"]["night"] = 1
    info = api["measure"](*args)
    assert info["fixed_camera_shift_m"] == 2
    assert not info["mode_responded"] and not info["switch_targets_match"]


@pytest.mark.parametrize(
    "fault", ["digest", "reorder", "extra", "incomplete", "pose", "area", "nan", "no_drag"]
)
def test_mismatched_cycle(fault):
    args = scene()
    steps, archive, layout, hashes = args
    s = archive["samples"][1]
    if fault == "digest":
        hashes[s["frame"]] = "wrong"
    if fault == "reorder":
        steps[2], steps[4] = steps[4], steps[2]
    if fault == "extra":
        steps[2]["args"]["actions"].append(dict(op="tap", x=5, y=42))
    if fault == "incomplete":
        archive["samples"].pop()
    if fault == "pose":
        s["eye"]["x"] += 1
    if fault == "area":
        s["regions"][0][1] += 1
    if fault == "nan":
        s["lighting"]["sunlight"] = float("nan")
    if fault == "no_drag":
        steps[4]["args"]["actions"][0]["to_y"] = 100
    with pytest.raises(ValueError):
        api["measure"](steps, archive, layout, hashes)


def test_verify_original_regions_on_an_archived_image():
    from PIL import Image, ImageStat

    path = api["HERE"].parent / "website/media/phase2/results/e05/05/three/overview.jpg"
    with Image.open(path) as image:
        mono = image.convert("L")
        boxes = api["rectangles"](*mono.size)
        values = [round(ImageStat.Stat(mono.crop(box)).mean[0], 3) for box in boxes]
        sample = dict(
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(), size=list(image.size), mean_8bit=values
        )
    api["check_image"](sample, path)
    values[3] += 1
    with pytest.raises(ValueError, match="brightness"):
        api["check_image"](sample, path)
    sample["sha256"] = "different"
    with pytest.raises(ValueError, match="hash"):
        api["check_image"](sample, path)


def test_interrupted_series_keeps_values_and_checks_each_frame():
    steps, series, layout, hashes = scene()
    series["complete"] = False
    series["samples"] = series["samples"][:4]
    info = api["measure"](steps, series, layout, hashes)
    assert info["incomplete"] and info["observations"] == 4
    assert info["night"] == [0, 1, 0, 1]
    assert "walked_m" not in info and "mode_responded" not in info
    series["samples"][-1]["sha256"] = "wrong"
    with pytest.raises(ValueError):
        api["measure"](steps, series, layout, hashes)
    series["samples"] = []
    assert api["measure"]([], series, layout, {})["observations"] == 0


def test_first_landscape_interruption_and_complete_sequences():
    vm = api["inspect"](api["HERE"] / "results", 6, "vm")
    first = vm["phone/landscape"]
    assert first["incomplete"] and first["observations"] == 4
    assert first["night"] == [0, 1, 0, 1]
    assert "walked_m" not in first
    portrait = vm["phone/portrait"]
    assert portrait["mode_responded"] and portrait["initial_light_change"]
    assert portrait["walked_m"] == 0
    three = api["inspect"](api["HERE"] / "results", 6, "three")
    assert three["phone/portrait"]["walked_m"] == pytest.approx(6.324, abs=0.001)
    assert three["phone/landscape"]["walked_m"] == pytest.approx(5.081, abs=0.001)
    for result in [vm, three]:
        for key in ["ride/desktop", "accelerated/portrait", "accelerated/landscape"]:
            obs = result[key]
            assert obs["mode_responded"] and obs["switch_targets_match"]
            assert obs["initial_light_change"] and obs["second_light_change"]
            assert obs["fixed_camera_shift_m"] < 0.01 and obs["turn_delta"] < 0.01
            assert obs["walked_m"] > 1 and obs["reset_error_m"] < 0.01


def test_first_replay_image_list_matches_observations():
    files = []
    histories = [api["inspect"](api["HERE"] / "results", 6, arm, manifest=files) for arm in ("vm", "three")]
    assert (
        len(files)
        == len(set(files))
        == sum(len(obs["night"]) for visits in histories for obs in visits.values() if "night" in obs)
    )
    assert "e05/06/vm/ride/desktop-light-night.jpg" in files
    assert "e05/06/vm/phone/landscape-light-dusk.jpg" in files
    assert "e05/06/vm/phone/landscape-light-walk.jpg" not in files
    assert all(f.startswith(("e05/06/vm/", "e05/06/three/")) and f.endswith(".jpg") for f in files)


@pytest.mark.parametrize("arm,total", [("vm", 10), ("three", 19)])
def test_lamp_segments_are_distinct_from_glow(arm, total):
    found = api["fixtures"](api["HERE"] / "results", arm)
    assert found["sites"] == total
    assert found["physical"] == found["segments"] == 2 * total
    for i in range(1, total + 1):
        a, b = [found["readings"][f"{part}-{i}"] for part in ("shaft", "glass")]
        for contact in (a, b):
            if arm == "vm":
                assert contact["first"] == "Vale Lamplight"
            else:
                assert contact["first"] == ["Copper lanterns & festival lights"]
        assert 0 < a["first_before_centre_m"] < b["first_before_centre_m"] < 0.20
