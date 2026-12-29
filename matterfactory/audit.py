"""Read the current library and verify deliveries without a model, editor or player."""

from collections import Counter
import json
import shutil
import subprocess

from . import controls
from .design import HERE, check, digest, encode, need, summary
from .factory import verify_delivery
from .sweep import observation, sample_motion, support_paths


def deliveries(lib, job, d):
    root = lib.folder(job["id"])
    files = verify_delivery(root)
    need("recipe.zip" in files, "Missing recipe")
    if job["status"] in ("built", "verified"):
        need("native/object.zip" in files, "Missing prefab")
    if job["status"] == "verified":
        need("native/play.zip" in files, "Missing player scene")
    data = job["info"]
    need(data["design_sha256"] == summary(d)["design_sha256"], "Design differs")
    for name, value in data["files"].items():
        path = root / "source" / name
        need(path.resolve() == path and path.is_relative_to(root / "source"), "Unexpected source location")
        need(digest(path.read_bytes()) == value, "Source differs from manifest")
    return len(files)


def _instrument(d, script, *, contacts=None):
    node = shutil.which("node")
    need(node, "Node runtime needed for the section check")
    data = check(d)
    if contacts is not None:
        data = dict(design=data, contacts=contacts)
    return json.loads(
        subprocess.run(
            [node, "--max-old-space-size=160", str(HERE / "web" / script)],
            input=encode(data).encode(),
            capture_output=True,
            env={},
            timeout=30,
            check=True,
        ).stdout
    )


def check_contacts(d, contacts):
    """Recheck geometric intersections at the precise peak poses of grid contacts."""
    data = _instrument(d, "axial.js", contacts=contacts)
    need(
        data.get("schema") == "matterfactory.axial/1"
        and data["density"] == 1024
        and len(data["results"]) == len(contacts)
        and sum(v["lines"] for v in data["results"]) <= 2_000_000
        and all(
            q["pair"] == c["pair"] and q["at"] == c["at"] and 0 <= q["hits"] <= q["lines"]
            for q, c in zip(data["results"], contacts, strict=True)
        ),
        "Incomplete axial measurements",
    )
    data["method_sha256"] = digest(
        b"".join((HERE / "web" / s).read_bytes() for s in ("axial.js", "layers.js", "volume.js"))
    )
    return data


def check_interfaces(d):
    """Intersect separate bodies before snapping the material boundaries to a voxel grid."""
    data = _instrument(d, "interfaces.js")
    need(
        data.get("schema") == "matterfactory.interfaces/1"
        and data["density"] == 128
        and 0 <= data["rays"] <= 2_000_000
        and type(data["pairs"]) is list,
        "Missing part interface check",
    )
    return data


def check_sections(d):
    result = _instrument(d, "sections.js")
    need(
        result.get("schema") == "matterfactory.sections/1"
        and result["density"] == 128
        and set(result["parts"]) == {p["id"] for p in d["parts"]}
        and all(r["lines"] >= 6 and r["tested"] >= r["solid"] > 0 for r in result["parts"].values())
        and all(
            result[k] == sum(r[k] for r in result["parts"].values())
            for k in ("tested", "lines", "solid", "disagree")
        ),
        "Missing layer profile samples",
    )
    return result


def current(lib, *, replay=False, sections=False, extended=False, support=False):
    """Report untested items and disagreements without deleting or upgrading evidence."""
    counts = Counter()
    modes = Counter()
    substrates = Counter()
    contacts = {}
    section_differences = {}
    overlaps = {}
    sweeps = {}
    links = {}
    issues = {}
    latest = lib.editions()
    counts["designs"] = len(latest)
    for i in latest:
        item = lib.get(i)
        root = lib.folder(i)
        info = item["info"]
        sha = info["design_sha256"]
        path = root / "inspection"
        counts[item["status"]] += 1
        modes[info["mode"]] += 1
        counts["parts"] += info["parts"]
        counts["moving"] += info["moving"]
        counts["brushes"] += info["operations"]
        notes = []
        try:
            d = lib.read(i)
            counts["archives"] += deliveries(lib, item, d)
            counts["checked_deliveries"] += 1
            native = item.get("result") or {}
            if "alignment" in d and item["status"] in ("built", "verified"):
                from .alignment import native_rounds

                rounds = native_rounds(d, root, native.get("alignment"))["observed"]["rounds"]
                counts["native_puzzles"] += 1
                counts["native_stops"] += len(rounds)
            if ("sorter" in d or "sight" in d) and item["status"] in ("built", "verified"):
                if "sight" in d:
                    from .sight import native_rounds as dial_rounds
                else:
                    from .sorter import native_rounds as dial_rounds

                rounds = dial_rounds(d, root, native)["observed"]["moves"]
                counts["native_puzzles"] += 1
                counts["native_stops"] += len(rounds)
            if "cart" in d and item["status"] in ("built", "verified"):
                from .cart import receipt

                receipt(d, root, native)
                counts["native_carts"] += 1
            if native.get("composition"):
                from .materials import remeasure

                result = remeasure(d, root, native["composition"])
                counts["native_compositions"] += 1
                counts["native_material_pairs"] += result["summary"]["matched"]
            if native.get("walls"):
                from .walls import readings

                logged = readings(d, root, native["walls"], verify_targets=sections)
                counts["native_wall_faces"] += logged["summary"]["matched"]
            if replay:
                c = controls.exercise(d, root / "source", info["key"])
            else:
                test = path / "controls.json"
                c = (
                    json.loads(test.read_bytes())
                    if test.is_file() and test.resolve() == test and test.stat().st_size < 12000
                    else {}
                )
            if (
                c.get("schema") == "matterfactory.controls/1"
                and c.get("design_sha256") == sha
                and c.get("key") == info["key"]
                and c.get("passed")
                and c.get("moved") == info["moving"]
            ):
                counts["controllers"] += 1
                counts["control_steps"] += c["frames"]
            else:
                notes.append("Missing or incomplete Lua exercise")
            if d["mode"] == "ride":
                if replay and shutil.which("node") and shutil.which("lua"):
                    from .rider import compare_track

                    motion = compare_track(d)
                    counts["ride_preview_checks"] += 1
                    counts["ride_preview_poses"] += motion["poses"]
                fit_path = path / "rider.json"
                if (
                    fit_path.is_file()
                    and fit_path.resolve() == fit_path
                    and fit_path.stat().st_size < 25000
                ):
                    fit = json.loads(fit_path.read_bytes())
                    need(
                        fit.get("schema") == "matterfactory.rider/1"
                        and fit.get("key") == info["key"]
                        and fit.get("design_sha256") == sha,
                        "No matching rider test",
                    )
                    for leaf in ("mounted.png", "turn.png"):
                        image = path / leaf
                        need(
                            image.resolve() == image
                            and image.stat().st_size < 4_000_000
                            and digest(image.read_bytes()) == fit["drawings"][leaf]["sha256"],
                            "Rider drawing differs",
                        )
                    counts["rider_checks"] += 1
                    counts["rider_poses"] += fit["frames"]
                    if "clearance" in fit:
                        spatial = fit["clearance"]
                        file = path / "clearance.json"
                        need(
                            file.resolve() == file
                            and file.is_file()
                            and file.stat().st_size < 1_000_000
                            and digest(file.read_bytes()) == spatial["sha256"],
                            "Rider clearance record differs",
                        )
                        evidence = json.loads(file.read_bytes())
                        need(
                            evidence.get("schema") == "matterfactory.clearance/1"
                            and evidence["design_sha256"] == sha
                            and evidence["key"] == info["key"]
                            and evidence["frames"] == spatial["frames"]
                            and evidence["passed"] == spatial["passed"]
                            and len(evidence["inspect"]) == spatial["inspect"],
                            "Inconsistent rider contacts",
                        )
                        counts["clearance_checks"] += 1
                        counts["two_glove_poses"] += evidence["bothHands"]
                        counts["clearance_poses"] += spatial["frames"]
                        counts["blocked_approaches"] += len(spatial["blocked"])
                        if not spatial["passed"]:
                            notes.append("Inspect the rider's access and body contacts")
                    else:
                        counts["clearance_untested"] += 1
                    if not fit.get("passed"):
                        notes.append("Check grips, pedal contacts and reach")
                else:
                    counts["rider_untested"] += 1
            parts = {p["id"] for p in d["parts"]}
            motion = observation(path, "movement", sha)
            if motion and set(motion["parts"]) == parts:
                counts["motion_checks"] += 1
                counts["motion_128"] += motion["density"] == 128
                counts["poses"] += motion["poses"]
                if motion["contacts"]:
                    contacts[i] = motion["contacts"]
                for name, r in motion["parts"].items():
                    if r["islands"] == 1:
                        counts["connected"] += 1
                    else:
                        notes.append("Separate solids in " + name)
                notes.extend(motion["warnings"])
            else:
                notes.append("Missing clearance report")
            stock = observation(path, "stock", sha)
            if stock and set(stock["parts"]) == parts:
                counts["material_checks"] += 1
                counts["cores"] += sum(r["inner"] > 0 for r in stock["parts"].values())
                for m, r in stock["materials"].items():
                    substrates[m] += r["inner"]
                for key in ("thin", "empty", "unlinked"):
                    if stock[key]:
                        notes.append(key.capitalize() + " parts include " + ", ".join(stock[key]))
                if stock["materials"].get("paint", {}).get("inner", 0):
                    notes.append("Check paint used inside solid parts")
                if abs(stock["lowest"]) > 1:
                    notes.append("Check base height against the floor")
            else:
                notes.append("Missing material report")
            if sections:
                bodies = check_interfaces(d)
                counts["interface_checks"] += 1
                counts["interface_lines"] += bodies["rays"]
                if bodies["pairs"]:
                    overlaps[i] = bodies["pairs"]
                    notes.append("Inspect intersecting brush solids at rest")
                report = check_sections(d)
                counts["section_checks"] += 1
                for k in ("tested", "solid", "lines", "disagree"):
                    counts["section_" + k] += report[k]
                if report["disagree"]:
                    notes.append("Analytic layers differ from sampled cells")
                    section_differences[i] = report["examples"]
            if support:
                link = support_paths(d)
                counts["support_checks"] += 1
                counts["support_poses"] += link["poses"]
                counts["gap_poses"] += link["unlinked"]
                counts["parts_for_review"] += len(link["issues"])
                links[i] = link
            if extended:
                report = sample_motion(d, extended=True)
                need(report, "Missing extended motion report")
                if support:
                    need(links[i]["poses"] == report["poses"], "Motion checks sampled different schedules")
                counts["extended_checks"] += 1
                counts["extended_poses"] += report["poses"]
                counts["extended_contacts"] += len(report["contacts"])
                sweeps[i] = {
                    k: report[k]
                    for k in (
                        "method_sha256",
                        "design_sha256",
                        "poses",
                        "span",
                        "contacts",
                        "under",
                        "warnings",
                    )
                }
                for name, r in report["parts"].items():
                    if r["islands"] != 1:
                        notes.append("Extended sweep found separate solids in " + name)
                if sections and report["contacts"]:
                    recheck = check_contacts(d, report["contacts"])
                    sweeps[i]["sections"] = recheck
                    for pair in recheck["results"]:
                        counts["peak_contact_pairs"] += 1
                        counts["peak_section_lines"] += pair["lines"]
                        if pair.get("unavailable"):
                            counts["peak_unavailable"] += 1
                        elif pair["hits"]:
                            counts["peak_intersections"] += 1
                            notes.append("Intersecting solids at the peak sampled pose of " + pair["pair"])
                notes.extend(note for note in report["warnings"] if note not in notes)
        except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as e:
            notes.append(f"Could not verify edition ({type(e).__name__})")
        if notes:
            issues[i] = notes
    return dict(
        schema="matterfactory.library/1",
        counts=dict(counts),
        actions=dict(modes),
        material_core_cells=dict(substrates),
        contacts=contacts,
        issues=issues,
        section_differences=section_differences,
        overlaps=overlaps,
        extended=sweeps,
        **({"support": links} if support else {}),
        lua="replayed" if replay else "recorded",
        scope="Current editions only. Counts refer to drawings and controller exercises. Built and verified refer to prior Studio checks. No engine or player was opened.",
    )
