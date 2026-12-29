"""Build a combined native library from operator-pinned prefab dependencies."""

from html import escape
import json
import xml.etree.ElementTree as ET
import zipfile

from .design import digest, encode, need
from .factory import verify_delivery
from .materials import remeasure
from .walls import readings
from .studio import SERVER, REVISION, dependencies, replay_files


def prefab_files(lib, i):
    """Match the prefab-only export to its signed-off source and native link graph."""
    root = lib.folder(i)
    receipt = lib.get(i)
    d = lib.read(i)
    job = receipt["info"]
    label = job["key"]
    folder = root / "native"
    need(receipt["status"] in ("built", "verified"), "Select a server-checked prefab")
    runtime = json.loads((folder / "server.json").read_text())["runtime"]
    need(
        (runtime["version"], runtime["hash"]) == (SERVER, REVISION),
        "Prefab uses a different Studio revision",
    )
    sums = verify_delivery(root)
    need("native/object.zip" in sums, "No prefab package")
    data = replay_files(d, root / "source", folder, job)
    files = json.loads((folder / "saved.json").read_text())
    body, _ = dependencies(d, files, label=label, legacy_demo=f"Voxels/{label} forearmr.am" not in data)
    allowed = body | {r + ".zma" for r in body}
    with zipfile.ZipFile(folder / "object.zip") as original:
        need(
            len(original.namelist()) == len(allowed)
            and set(original.namelist()) == {"Montage/" + k for k in allowed},
            "Unexpected prefab package contents",
        )
        for k in allowed:
            name = "Montage/" + k
            need(
                original.getinfo(name).file_size == len(data[k]) and original.read(name) == data[k],
                "Prefab package differs from the native receipt",
            )
    return {k: digest(data[k]) for k in sorted(allowed)}


def reserve(name, seen, guid, guids):
    """No aliasing on case-insensitive volumes or through asset identifiers."""
    need(name.casefold() not in seen and guid not in guids, "Duplicate native path or asset identifier")
    seen.add(name.casefold())
    guids.add(guid)


def shelf(lib, records, latest):
    catalog = []
    images = {}
    entries = {}
    seen = set()
    guids = set()
    for row in records:
        i = row["id"]
        root = lib.folder(i)
        job = lib.get(i)
        info = job["info"]
        label = info["key"]
        data = prefab_files(lib, i)
        for k, pin in data.items():
            f = root / "native/Montage" / k
            if k.endswith(".zma"):
                raw = f.read_bytes()
                need(digest(raw) == pin, "Modified native sidecar")
                reserve(k, seen, ET.fromstring(raw).findtext("id"), guids)
            entries["Montage/" + k] = (f, pin)
        d = lib.read(i)
        raw = encode(d).encode()
        entries["Recipes/" + label + ".json"] = (raw, info["design_sha256"])
        path = root / "source/proof.png"
        pin = info["files"]["proof.png"]
        thumbnail = "Drawings/" + label + ".png"
        entries[thumbnail] = (path, pin)
        images[label] = thumbnail
        measurements = None
        if job.get("result") and job["result"].get("composition"):
            measurements = "Measurements/" + label + ".json"
            body = encode(remeasure(d, root, job["result"]["composition"])).encode()
            entries[measurements] = (body, digest(body))
        walls = None
        measured = (job.get("result") or {}).get("walls")
        if measured and measured.get("tested"):
            walls = "Sections/" + label + ".json"
            body = encode(readings(d, root, measured)).encode()
            entries[walls] = (body, digest(body))
        stops = None
        if "alignment" in d:
            from .alignment import native_rounds

            stops = "Stops/" + label + ".json"
            body = encode(native_rounds(d, root, (job.get("result") or {}).get("alignment"))).encode()
            entries[stops] = (body, digest(body))
        if "sorter" in d or "sight" in d:
            if "sight" in d:
                from .sight import native_rounds as dial_rounds
            else:
                from .sorter import native_rounds as dial_rounds

            stops = "Stops/" + label + ".json"
            body = encode(dial_rounds(d, root, job.get("result"))).encode()
            entries[stops] = (body, digest(body))
        run = None
        if "cart" in d:
            from .cart import receipt as cart_report

            run = "Handcarts/" + label + ".json"
            body = encode(cart_report(d, root, job.get("result"))).encode()
            entries[run] = (body, digest(body))
        catalog.append(
            dict(
                id=i,
                key=label,
                name=d["name"],
                status=job["status"],
                mode=d["mode"],
                latest=i in latest,
                volumes=len(d["parts"]),
                server=SERVER,
                revision=REVISION,
                prefab=f"Montage/{label}/{label}.aePrefab",
                source="Recipes/" + label + ".json",
                measurements=measurements,
                walls=walls,
                stops=stops,
                cart=run,
                design_sha256=info["design_sha256"],
            )
        )
    page = guide(catalog, images)
    return entries, catalog, page


def guide(catalog, images):
    cards = []
    for r in catalog:
        key = escape(r["key"])
        state = "Player checks passed" if r["status"] == "verified" else "Server checked"
        counts = r.get("measurements")
        receipt = f'<a href="{escape(counts)}" download>Volumes</a>' if counts else ""
        if r.get("walls"):
            receipt += f'<a href="{escape(r["walls"])}" download>Wall spacing</a>'
        if r.get("stops"):
            receipt += f'<a href="{escape(r["stops"])}" download>Puzzle stops</a>'
        if r.get("cart"):
            receipt += f'<a href="{escape(r["cart"])}" download>Cart run</a>'
        cards.append(f"""<article>
          <a href="{escape(images[key])}"><img width="500" height="350" src="{escape(images[key])}" loading="lazy" alt="View {escape(r["name"])} drawing"></a>
          <div><small>{escape(r["mode"]).upper()} · {r["volumes"]} parts · {state}</small>
          <h2>{escape(r["name"])}</h2><code>{key}</code><footer>
          <a href="{escape(r["prefab"])}" download>Prefab</a>
          <a href="{escape(r["source"])}" download>Design JSON</a>{receipt}</footer></div></article>""")
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>MatterFactory · Native prefabs</title>
    <style>
    *{{box-sizing:border-box}}body{{font:16px/1.55 system-ui;margin:auto;padding:3vw;background:#faf9f5;color:#142f30;max-width:1450px}}
    h1,h2{{font-family:Georgia,serif;line-height:1.04;font-weight:500;letter-spacing:-.03em}}h1{{font-size:clamp(36px,6vw,76px);margin:.3em 0}}
    p,details{{max-width:80ch}}main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,285px),1fr));gap:18px;margin:2em 0}}
    article{{background:white;border:1px solid #d5dad3;overflow:hidden;border-radius:12px}}img{{display:block;width:100%;height:auto}}article div{{padding:18px}}
    h2{{font-size:27px;margin:.45em 0}}small,code{{letter-spacing:.03em}}code{{user-select:all;overflow-wrap:anywhere;color:#8c3717}}
    a,summary{{color:#005c56;text-underline-offset:4px;cursor:pointer}}footer{{display:flex;flex-wrap:wrap;gap:3px 17px;padding-top:.45em}}a{{padding:.5em 0}}article>a{{display:block;padding:0}}summary{{font-weight:600;padding:10px 0}}
    </style>
    <header><small>MATTERFACTORY &nbsp; / &nbsp; VIRTUAL MATTER {SERVER}</small>
    <h1>{len(cards)} native prefabs</h1>
    <p>Unpack this archive first. Copy the contents of <b>Montage</b> into the Montage folder of a clean matching project, preserving the subfolders and every .zma sidecar. Stop if a file would be replaced. Find each prefab by the short identifier below its drawing. The standalone prefab files depend on the other folders.</p>
    <details><summary>Connect the controls in your game</summary>
    <p>Insert an instance and wait for <code>object:FindScript("MF Rig"):bind()</code> to succeed. From the server send both press and release via <code>rig:interact("use", down, playerX, playerZ)</code> with the player's actual coordinates in the root’s local frame. Assign one operator and validate permission, range and inputs. Send cue, brake and reset the same way.</p>
    <p>Call <code>rig:drive(dt, throttle, steering, heading, boundary)</code> every tick. Use values between −1 and 1 for throttle and steering. Heading is in radians. Stationary props take zero movement input. The host supplies the player, camera, interaction controls, ownership and world collisions. Y points up and X points forward.</p>
    <p>Hold to operate a spring. A latch opens and closes, a toggle starts and stops, and an index advances a quarter turn per press. On a ride, slow down before dismounting. Use the JSON to rebuild an edited copy in MatterFactory.</p>
    <p>Each drawing depicts the design. Server checks tested an independent native instance. Player checks refer to the separate demo scene on desktop and two emulated phone orientations. This pack contains only reusable objects and their dependencies, plus the drawings and recipes.</p>
    </details></header><main>{"".join(cards)}</main></html>""".encode()
