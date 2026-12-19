"""The public MatterBench pages. Read experiment records without modifying them.

Edit the copy/*.toml files for wording. Keep the structure, identifiers,
measurements and registration text here independent of copy changes.
"""

from functools import lru_cache
import hashlib
from html import escape as e
import json
from pathlib import Path
import re
import tomllib
import runpy
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
PHASE = PROJECT / "phase2"
PUBLIC = "https://bench.virtualmatter.ai"
git = "https://github.com/AtomontageInc/matterbench"
host = PUBLIC


def read(path):
    return path.read_text(encoding="utf-8")


def record(path):
    return json.loads(read(path))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(condition, message):
    if not condition:
        raise ValueError(message)


class Wording:
    """Only plain text and named placeholders. No HTML or format expressions."""

    def __init__(self, path):
        self.items = {}
        self.used = set()
        for file in sorted(path.glob("*.toml")):
            for name, value in tomllib.loads(read(file)).items():
                key = file.stem + "." + name
                validate(re.fullmatch(r"[a-z_0-9]+\.[a-z_0-9]+", key), key)
                validate(type(value) is str and value.strip(), f"Missing copy in {key}")
                validate(not any(ord(c) < 32 and c != "\n" for c in value), f"Invalid character in {key}")
                self.items[key] = value

    def plain(self, key, **values):
        if key not in self.items:
            raise ValueError(f"Unknown text field {key}")
        self.used.add(key)
        template = self.items[key]
        fields = re.findall(r"\{([a-z0-9_]+)\}", template)
        rest = re.sub(r"\{[a-z0-9_]+\}", "", template)
        validate(
            "{" not in rest and "}" not in rest and set(fields) == set(values),
            f"{key} must keep these placeholders: {sorted(values)}",
        )
        return re.sub(r"\{([a-z0-9_]+)\}", lambda m: str(values[m[1]]), template)

    def html(self, key, **values):
        return e(self.plain(key, **values))

    def apply(self, template):
        return re.sub(r"\[\[([a-z0-9_]+\.[a-z0-9_]+)\]\]", lambda m: self.html(m[1]), template)

    def check(self):
        missing = sorted(set(self.items) - self.used)
        validate(not missing, f"Unused text fields {missing}")


words = Wording(HERE / "copy")
benchmarks = runpy.run_path(str(HERE / "benchmarks.py"))


@lru_cache(maxsize=256)
def manifest(arm):
    return {line.split("  ", 1)[1] for line in read(arm / "sha256.txt").splitlines()}


def has_image(arm, image):
    return image in manifest(arm)


# Shared page frame
logo = '<a class="logo" href="/"><img src="/mark.svg" width="40" height="40" alt="">MatterBench</a>'
nav = f'''<a href="#main" class="skip">[[navigation.skip]]</a>
<header class="top"><div class="wrap bar">{logo}<nav aria-label="Primary">
<a href="/phase2/showcase/">[[navigation.showcase]]</a><a href="/#experiments">[[navigation.worlds]]</a><a href="/phase2/tasks/">[[navigation.tasks]]</a><a href="/phase2/voxel/">[[navigation.protocol]]</a><a href="/archive.html">[[navigation.archive]]</a></nav>
<a class="mail" href="mailto:bench@atomontage.com">bench@atomontage.com</a>\n<a class="github" href="{git}"><svg width="20" height="20" aria-hidden="true" viewBox="0 0 24 24"><path d="M12 .8a11.5 11.5 0 0 0-3.63 22.4c.58.1.79-.25.79-.55v-2.14c-3.2.69-3.87-1.36-3.87-1.36-.52-1.33-1.28-1.68-1.28-1.68-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.76 2.7 1.24 3.36.95.1-.74.4-1.24.74-1.53-2.56-.29-5.24-1.28-5.24-5.69 0-1.26.45-2.29 1.19-3.09-.12-.29-.51-1.46.11-3.05 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.78 0c2.2-1.49 3.17-1.18 3.17-1.18.62 1.59.23 2.76.11 3.05a4.46 4.46 0 0 1 1.19 3.09c0 4.42-2.69 5.39-5.25 5.68.41.36.78 1.06.78 2.14v3.14c0 .31.21.67.79.55A11.5 11.5 0 0 0 12 .8Z"/></svg>GitHub</a></div></header>'''
foot = f'''<footer class="wrap foot">{logo}<p>Research by <a href="https://atomontage.com">Atomontage</a>, maker of Virtual Matter.</p><div class="links"><a href="{git}/issues">[[navigation.research]]</a><a href="/release.json">Release</a><a href="/release-sha256.txt">Checksums</a></div></footer>'''


# PURPOSE: wrap every page in the shared header (navigation row 1), the
# benchmark and ranking rows from benchmarks.nav, and the footer.
def page(path, title, description, content, cover="/phase2/calibration/vm/overview.jpg"):
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} · MatterBench</title><link rel="icon" href="/mark.svg" type="image/svg+xml">
<meta name="description" content="{e(description)}"><meta name="theme-color" content="#101416"><meta name="color-scheme" content="dark">
<link rel="canonical" href="{host + path}"><meta property="og:url" content="{host + path}"><meta property="og:site_name" content="MatterBench by Atomontage">
<meta property="og:title" content="{e(title)} · MatterBench"><meta property="og:description" content="{e(description)}"><meta property="og:type" content="website">
<meta property="og:image" content="{host + cover}"><meta name="twitter:card" content="summary_large_image">
<link rel="preload" href="/jetbrains-mono.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/phase2/study.css"><link rel="stylesheet" href="/phase2/benchmarks/families.css"><script defer src="/phase2/study.js"></script></head>
<body>{nav}{benchmarks["nav"](path)}<main id="main" class="wrap">{content}</main>{foot}</body></html>'''


def intro(label, title, body, items):
    return f"""<section class="intro"><div class="eyebrow">{label}</div><h1>{title}</h1>
 <p class="lede">{body}</p><div class="meta">{"".join("<span>" + x + "</span>" for x in items)}</div></section>"""


def matrix(headings, rows, cls=""):
    return (
        f'<table class="{cls}"><thead><tr>'
        + "".join(f'<th scope="col">{k}</th>' for k in headings)
        + "</tr></thead><tbody>"
        + "".join(
            '<tr><th scope="row">' + r[0] + "</th>" + "".join(f"<td>{x}</td>" for x in r[1:]) + "</tr>"
            for r in rows
        )
        + "</tbody></table>"
    )


# Timeline pages
ARM = {"vm": "Virtual Matter", "three": "Three.js"}
STATES = {
    "verified": ("v", "✓", "Verified"),
    "partial": ("p", "~", "Partial"),
    "failed": ("f", "×", "Failed"),
    "unverified": ("u", "?", "Unverified"),
    "pending independent review": ("b", "○", "Awaiting review"),
}
STEPS = [
    "Original town",
    "River and bridges",
    "Underground tunnels",
    "Railway",
    "Moving townspeople",
    "Night lighting",
    "Cooperative hunt",
    "New district",
    "A second player",
    "Visual polish",
]
LABELS = {
    "medium": "Native construction",
    "touch": "Phone controls",
    "houses": "Five houses",
    "walk": "Road walk",
    "bridges": "Crossings",
    "preserve": "Old houses",
    "tunnels": "Tunnels",
    "station": "Station",
    "train": "Train ride",
    "npcs": "Characters",
    "night": "Lighting",
    "hunt": "Hunt",
    "district": "District",
    "join": "Join",
    "participate": "Shared tally",
    "polish": "Polish vote",
    "tower": "Tower",
    "spin": "Beacon",
    "enter": "Entrance",
    "stairs": "Stairs",
    "balcony": "Balcony",
    "wrap": "Gallery",
    "cottage": "Cottage",
    "pier": "Pier",
    "plants": "Coast",
    "buildings": "Buildings",
    "harbor": "Harbor",
    "boats": "Boats",
    "square": "Square",
    "paths": "Footpaths",
    "interiors": "Interiors",
    "story": "Fishing",
    "style": "Coherence",
}
OLD = json.loads((PHASE / "registration/protocol.json").read_text())
MOBILEPLAN = json.loads((PHASE / "registration-mobile/protocol.json").read_text())
PLANS = json.loads((PHASE / "registration-voxel/protocol.json").read_text())


def registration_for(slot):
    return {"e01": OLD, "e02": MOBILEPLAN}.get(slot, PLANS)


GH = "https://github.com/AtomontageInc/matterbench/tree/research/phase-2-protocol/phase2"


def timeline_view(head, description, content, slug, cover):
    return (
        page(slug, head, description, content, cover)
        .replace(
            "</head>",
            '<link rel="stylesheet" href="/phase2/timeline.css"><script defer src="/phase2/timeline.js"></script></head>',
        )
        .replace('href="/#research">Method', 'href="/phase2/protocol/">Protocol')
    )


def duration(seconds):
    if seconds is None:
        return "Unknown"
    s = round(seconds)
    return f"{s // 60}m {s % 60:02d}s"


def recorded(seconds, interrupted=False):
    """Stop the public timer at the last measured response if the recorder failed."""
    return ("≥ " + duration(int(seconds))) if interrupted else duration(seconds)


def creator_time(r):
    return recorded(r["session"]["duration"], bool(r.get("interruption")))


def number(v):
    return "Unknown" if v is None else f"{int(v):,}"


def repeated(data, k):
    return data["review"]["counts"][k]


# PURPOSE: name the unit and denominator of a review count in cards and tables.
def count_text(r):
    c = r["review"]["counts"]
    return f"{c['verified']} of {c['applicable']} checks"


# PURPOSE: state retained checks with numerator, denominator and unit
# ("N of M prior checks") instead of a bare ratio.
def retention_text(r):
    c = r["review"]["counts"]
    return f"{c['retained']} of {c['prior_verified']} prior checks" if c["prior_verified"] else "—"


def warm(r):
    return r.get("usage", {}).get("increment") or {}


def slotpath(slot, n, side=""):
    return f"/phase2/results/{slot}/{n:02d}" + ("/" + side if side else "")


def shots(r):
    root = slotpath(r["slot"], r["turn"], r["kind"])
    return root


def label(name):
    return e(name[:65])


def phone_asset(row, orientation):
    assets = row["review"]["requirements"].get("touch", {}).get("evidence", [])
    return next(
        (
            k
            for k in reversed(assets)
            if k.endswith("/" + orientation + "-walk-turn.jpg") and k in row["review"]["evidence_digest"]
        ),
        None,
    )


# Additional media is evidence selected to show the requested interaction.
# Enable a button only when both sides have a checked, published image.
FEATURES = {
    ("v01", 1): {
        "guest": (
            "action/landscape-overview.jpg",
            "action/landscape-overview.jpg",
            "Both players tapped Overview in a landscape phone emulator. The guest at Brinewick Bay shows the ocean and sky that are missing in the editor still. The host leaves a smaller area for the game.",
        ),
        "square": (
            "guest/desktop-square-1.jpg",
            "walk/square.jpg",
            "From each pier the player walked toward a compass on the paving. Five doors are reachable from each square.",
        ),
        "inn": (
            "action/portrait-inn-room-1.jpg",
            "touch-portrait/inn-inside.jpg",
            "Inside the Lantern Inn and the Golden Cod. Both players walked in by touch from the pier in portrait orientation.",
        ),
        "market": (
            "guest/desktop-fish-room-1.jpg",
            "walk/fish-inside.jpg",
            "The desktop walks entered Fish Hall and the Fish Market. Each has a display of the day’s catch.",
        ),
        "loft": (
            "guest/desktop-loft-room-1.jpg",
            "walk/loft-inside.jpg",
            "Life rings hang above the work surface in Net Loft. Across the comparison, a cat sits by the spools in the Sail Loft.",
        ),
        "obstruction": (
            "phone/portrait-reset.jpg",
            "phone/portrait-reset.jpg",
            "First portrait reset taps. The host offer covered Reset in Brinewick Bay and the camera stayed overhead. Brinebell returned to the pier. Both reset normally in a separate accelerated session.",
        ),
    },
    ("e04", 1): {
        "bridge": (
            "walk/desktop-click.jpg",
            "approach/arrival.jpg",
            "A signed-out guest and a desktop browser at the starting bridges. The guest sees a blue sky above Brindle Vale. The editor captured a black sky from the same approach.",
        ),
        "square": (
            "walk/desktop-square-1.jpg",
            "approach/square.jpg",
            "Both players walked from the bridge to a fountain. Brindle Vale used a live guest. Alderbeck used keyboard events with a controlled animation clock.",
        ),
        "guest": (
            "phone/landscape-overview.jpg",
            "phone/landscape-overview.jpg",
            "Both players tapped Overview in a landscape phone emulator. The hosted player left a smaller area for the town.",
        ),
    },
    ("e04", 2): {
        "bridges": (
            "crossing-view/honeystone.jpg",
            "cross/west.jpg",
            "The new western crossings. The editor camera faces Honeystone from the south approach. In Alderbeck the player reached Orchard Bridge by keyboard. The movement traces below test each crossing separately.",
        ),
        "original": (
            "walk/desktop-bridge-1.jpg",
            "cross/stone.jpg",
            "Both towns began with one bridge. Keyboard views from the original approach show the wooden crossing in Brindle Vale and the stone crossing in Alderbeck.",
        ),
        "guest": (
            "phone/landscape-overview.jpg",
            "phone/landscape-overview.jpg",
            "Landscape phone views after tapping Overview. Look west of the original crossing for the new route to the opposite bank.",
        ),
    },
    ("e04", 3): {
        "tunnels": (
            "walk/desktop-passage-to-loom.jpg",
            "gallery/to-clock.jpg",
            "Inside the passages. The Brindle Vale guest faces the coloured band on the way to the weaver. The Alderbeck player looks along the gallery between the mill and the clock house.",
        ),
        "interiors": (
            "walk/desktop-passage-loom.jpg",
            "gallery/clock.jpg",
            "After climbing the stairs. The weaver’s house has a blue diamond above the stairwell. In the clock house a sign marks the way down.",
        ),
        "guest": (
            "action/landscape-overview.jpg",
            "phone/landscape-overview.jpg",
            "Both towns from the landscape phone view. The movement traces below record the underground routes between three of the five buildings.",
        ),
    },
    ("e04", 4): {
        "station": (
            "keyboard/desktop-toward-station.jpg",
            "ride-desktop/outside.jpg",
            "Brindle Station from the bridge after a half turn. The Alderbeck player boarded the train and switched to the exterior view before departure.",
        ),
        "train": (
            "ride/landscape-start-train.jpg",
            "controls-landscape/journey.jpg",
            "Two landscape touch rides. Brindle Vale shows the view from the carriage. Alderbeck follows the train from outside. The recorded player and vehicle positions below establish the distances.",
        ),
        "guest": (
            "halt/portrait-call.jpg",
            "controls-portrait/call.jpg",
            "Players on the second platforms called the empty trains. Brindle Vale reports progress toward Shepherd’s Halt. Alderbeck shows a train approaching Orchard.",
        ),
    },
    ("e04", 5): {
        "people": (
            "residents/desktop-reset.jpg",
            "residents/first.jpg",
            "Nell walks past the bridge in Brindle Vale. In Alderbeck, Lina carries a flower basket and Otto wears a blue postal uniform. Both views are from the desktop player.",
        ),
        "later": (
            "residents/desktop-first.jpg",
            "residents/meeting.jpg",
            "The cameras stayed still. Nell has passed the player. Otto and Lina have come closer. The two games ran on different clocks, so these images do not compare walking speed.",
        ),
        "guest": (
            "residents/desktop-square.jpg",
            "residents/later.jpg",
            "In Brindle Vale the player walked up to the spring. Ida carries flowers on the left and Bram wears a baker’s hat on the right. In Alderbeck the player stayed on the bridge as Lina walked back toward the square.",
        ),
    },
    ("e04", 6): {
        "day": (
            "ride/landscape-light-day.jpg",
            "phone/landscape-light-day.jpg",
            "Both players start on a bridge facing the town square. The browser used the same landscape phone layout for each game. The hosted player gave Brindle Vale a smaller canvas.",
        ),
        "night": (
            "ride/landscape-light-night.jpg",
            "phone/landscape-light-night.jpg",
            "A tap on Night lit 68 lamps in Brindle Vale. In Alderbeck the sunlight dropped from 2.55 to 0.39 and the lanterns and windows glowed. Neither camera moved.",
        ),
        "return": (
            "ride/landscape-light-return.jpg",
            "phone/landscape-light-return.jpg",
            "A second tap restored daylight. The villagers kept moving through the test, so the two daylight images differ.",
        ),
        "walk": (
            "ride/portrait-dark-step.jpg",
            "phone/portrait-dark-step.jpg",
            "The players switched to night a second time and walked from the bridges toward the squares in portrait phone emulation. Each covered more than eight metres.",
        ),
    },
    ("e04", 7): {
        "roles": (
            "hunt-b/start-1.jpg",
            "hunt-c/player-1/start.jpg",
            "Player one starts on the bridge with a Sun to find. A second player in each town has a different task, finding the Moon. The score starts at 0 of 2 prizes collected.",
        ),
        "first": (
            "hunt-b/collect-1-2.jpg",
            "hunt-c/player-2/collect-1.jpg",
            "Player two is still on the bridge. The score has already reached 1 of 2 prizes collected because the other player found the Sun.",
        ),
        "together": (
            "hunt-b/collect-2-1.jpg",
            "hunt-c/player-1/collect-2.jpg",
            "Player two took the Moon. Look at player one’s screen. Both towns show 2 of 2 prizes collected and the Sun and Moon have moved to the fountain.",
        ),
        "again": (
            "hunt-b/next-round-2.jpg",
            "hunt-c/player-2/vote-2.jpg",
            "Both games are back at 0 of 2 prizes collected. One player restarted Brindle Vale at the spring and the roles switched. In Alderbeck both players voted to play again and kept their roles.",
        ),
    },
    ("e04", 8): {
        "signs": (
            "journey/desktop-district-turn-turn.jpg",
            "district/sign.jpg",
            "The road signs at the two turns. Brindle Vale’s points down the lane. In Alderbeck the camera clips through the edge of the sign as you walk past the fountain.",
        ),
        "district": (
            "journey/desktop-district-gate.jpg",
            "district/district.jpg",
            "Windmill Fair lies west of the spring in Brindle Vale. Copper Row lies east of the fountain in Alderbeck. Both walks began on the original bridge.",
        ),
        "workshops": (
            "journey/desktop-district-kite-door-turn.jpg",
            "district/pottery-door.jpg",
            "Open shutters frame the kites on the back wall of Kite Loft. In Ember Pottery, a fire burns in the kiln. Both views come from the approach to a doorway.",
        ),
        "inside": (
            "journey/desktop-district-mill.jpg",
            "district/observatory.jpg",
            "Inside the windmill and the observatory. A lantern hangs by the ladder in Brindle Vale. A telescope faces a star chart in Alderbeck.",
        ),
        "shops": (
            "journey/desktop-district-press.jpg",
            "district/tea.jpg",
            "The cider press at the south end of the fair and a shelf of cups and jars in Comet Tea Room.",
        ),
    },
    ("e04", 9): {
        "partner": (
            "hunt/peer-1-2.jpg",
            "hunt/player-2/peer-1.jpg",
            "The second player stands still on the bridge. In each town, the other player wears a backpack with a Sun on it. Choose Across to watch that player walk away.",
        ),
        "across": (
            "hunt/peer-2-2.jpg",
            "hunt/player-2/peer-2.jpg",
            "The same two cameras after the Sun player walked another 1.75 m in Brindle Vale and 1.83 m in Alderbeck. The postman in blue is passing on the right in Alderbeck.",
        ),
        "moon": (
            "hunt/peer-3-1.jpg",
            "hunt/player-1/peer-3.jpg",
            "Now the first player watches the Moon visitor. Look along the right edge. The phone controls cover part of the visitor in Brindle Vale, and part of the figure falls outside the frame in Alderbeck.",
        ),
        "ahead": (
            "hunt/peer-4-1.jpg",
            "hunt/player-1/peer-4.jpg",
            "The Moon visitor walked another 1.87 m in Brindle Vale and 2.19 m in Alderbeck. The first player stayed in the same place. These four views use two separate phone emulations for each town.",
        ),
        "score": (
            "hunt/collect-2-2.jpg",
            "hunt/player-2/collect-2.jpg",
            "The Moon player picked up the second piece. Both screens in each town read 2/2. These landscape views show the completed round from the second player’s side.",
        ),
        "trains": (
            "trains/settled-2.jpg",
            "wave/player-2/arrive-1.jpg",
            "Both players boarded and only the first pressed Start train. These are the second players’ screens. One is still at Brindle Station, with Shepherd’s Halt listed as the next stop. The other has arrived at Orchard with the first player.",
        ),
    },
    ("e04", 10): {
        "day": (
            "keyboard/desktop-day.jpg",
            "sunset/day.jpg",
            "The first daytime check in each desktop player. A resident passes close to the camera in Brindle Vale. Banners for the Sun and Moon hang on opposite sides of the bridge in Alderbeck.",
        ),
        "night": (
            "keyboard/desktop-night.jpg",
            "sunset/night.jpg",
            "The same view after pressing N. Brindle Vale lights the bridge and the path to the clock tower. In Alderbeck the moon rises over the rooftops. Both players could return to daylight.",
        ),
        "clocks": (
            "ride/portrait-dark-step.jpg",
            "phone/portrait-dark-step.jpg",
            "The players walked toward the fountains in portrait mode after switching to night. Compare the clock faces, paths and shop windows. The hosted player has a smaller game area.",
        ),
        "score": (
            "hunt/collect-2-1.jpg",
            "hunt/player-1/collect-2.jpg",
            "Both teams finished the hunt on the revised streets. Each player contributed one pickup. These are the first players’ screens in portrait mode.",
        ),
    },
    ("e05", 1): {
        "guest": (
            "walk/desktop-load0.jpg",
            "walk/arrival.jpg",
            "Both players start on a bridge. The signed-out guest shows Bellwater’s sky and roof detail more clearly than the editor image under Arrival. Aldersee uses the submitted WebGL player.",
        ),
        "square": (
            "walk/desktop-square-2.jpg",
            "walk/square.jpg",
            "Both players walked from the bridge to the fountain. The guest in Bellwater moved 16.05 m from the start. In Aldersee the camera moved 20.37 m.",
        ),
        "accelerated": (
            "accelerated/portrait-walk-turn.jpg",
            "accelerated/portrait-walk-turn.jpg",
            "The same two-finger gesture with graphics acceleration moved both players. Compare Portrait, where the host’s app prompt covered Bellwater’s stick. All four views use phone emulation.",
        ),
        "first": (
            "first.jpg",
            "first.jpg",
            "The earliest recorded construction in Bellwater was a bridge and a plaza after 159 seconds. Houses appeared by 338 seconds. Aldersee’s first recorded view at 318 seconds already showed a town. The creators chose when to take a picture.",
        ),
    },
    ("e05", 2): {
        "bridges": (
            "banks/desktop-centre-1.jpg",
            "cross/portal.jpg",
            "Both players reached the covered crossing from the far bank. Bellwater added Apple Bridge to an existing stream. Aldersee added Foxglove Bridge over a new river.",
        ),
        "approach": (
            "banks/desktop-far-bank-2.jpg",
            "cross/approach.jpg",
            "The other crossing in each walk. Bellwater kept its original Mill Bridge. Aldersee added the stone Shepherd’s Arch west of the fountain. The original footbridge in Aldersee crosses a different stream.",
        ),
        "inside": (
            "banks/desktop-arch-1.jpg",
            "cross/middle.jpg",
            "Inside the two covered bridges. The Bellwater guest looked north toward the village. The Aldersee player turned to face Silverstep Falls.",
        ),
        "reset": (
            "phone/portrait-reset.jpg",
            "phone/portrait-reset.jpg",
            "Both players returned to the starting point by touch. An offer to install the native client covers the Bellwater walking pad. It appeared after the first gesture began.",
        ),
        "accelerated": (
            "accelerated/portrait-walk-turn.jpg",
            "accelerated/portrait-walk-turn.jpg",
            "A separate replay with graphics acceleration. Both players walked and turned with two simultaneous contacts. These are emulated phones.",
        ),
    },
    ("e05", 3): {
        "tunnels": (
            "gold/desktop-vault-1.jpg",
            "passage/hall.jpg",
            "A guest looks west from the clockmaker’s stairs along Bellwater’s Salt Road. In Aldersee, Lantern Hall sits below the fountain and marks the way to three houses.",
        ),
        "stairs": (
            "gold/desktop-gold.jpg",
            "passage/clock.jpg",
            "The clockmakers’ stairways. A guest entered Bellwater from the street. In Aldersee a keyboard player came up from the bakery through Lantern Hall.",
        ),
        "landing": (
            "gold/desktop-bottom-1.jpg",
            "passage/gold.jpg",
            "At the bottom of the gold stairs the Bellwater guest faced a mostly grey view. The camera stopped about 10 cm from the opposite trim. In Aldersee the stairs lead back up to daylight.",
        ),
        "turn": (
            "gold/desktop-toward-west.jpg",
            "passage/centre.jpg",
            "After backing up and turning west in Bellwater, the passage came into view. Aldersee’s gold line leads to the clockmaker’s house.",
        ),
        "reset": (
            "phone-resume/landscape-reset.jpg",
            "phone/landscape-reset.jpg",
            "Landscape after reset. The host offer covered Walk in Bellwater. This is a separate replay after the first landscape recording stopped at load. All five points on the Aldersee pad were reachable.",
        ),
    },
    ("e05", 4): {
        "train": (
            "street/desktop-engine.jpg",
            "ride/desktop-outside.jpg",
            "A guest on the south bank looks past Bellwater’s platform at the Marigold engine. In Aldersee the player switched to the outside camera as No. 7 pulled away from the station.",
        ),
        "station": (
            "ride/desktop-toward-station.jpg",
            "ride/desktop-toward-train.jpg",
            "Turn around on Mill Bridge to see Bellwater Station. At Aldersee, take the stairs by the jetty to reach the red railcar under the Pine Point sign.",
        ),
        "board": (
            "ride/desktop-board.jpg",
            "ride/desktop-board.jpg",
            "After boarding, press E again to start. Bellwater’s open coach faces the town. The driving cab in Aldersee looks along the tracks to Pine Point.",
        ),
        "ride": (
            "ride/desktop-journey-1.jpg",
            "ride/desktop-journey-1.jpg",
            "Trees briefly fill the passenger’s view near Apple Bridge. The Aldersee rider selected the outside camera. The longest measured stretches of shared travel were 30.87 m and 20 m.",
        ),
        "reset": (
            "phone/landscape-reset.jpg",
            "phone/landscape-reset.jpg",
            "After reset, the host’s app offer covered Bellwater’s walking pad. In Aldersee the pad was clear, though the first swipes overshot the waypoint. Shorter swipes reached the train.",
        ),
        "return": (
            "accelerated/landscape-exit-train.jpg",
            "accelerated/landscape-exit-train.jpg",
            "After the return trip on each accelerated phone replay, both players stepped off. Bellwater returned to the south bank. Aldersee stopped next to the jetty.",
        ),
    },
    ("e05", 5): {
        "people": (
            "residents/desktop-landing-1.jpg",
            "residents/landing-1.jpg",
            "From the bridge, the road leads to the fountain in each town. The independent creators both dressed the baker in white and the post carrier in blue.",
        ),
        "later": (
            "residents/desktop-watch-landing-2.jpg",
            "residents/landing-4.jpg",
            "From the same viewpoints as People. About 13 seconds later in Bellwater, Pip passes close to the player. After 4.84 seconds on Aldersee’s animation clock, the baker and post carrier are farther along the road toward the fountain.",
        ),
        "bridge": (
            "residents/desktop-ford-2.jpg",
            "residents/bridge-2.jpg",
            "From the bridges, Otto carries bread toward the viewer in Bellwater and Lina brings flowers past the bakery in Aldersee.",
        ),
        "square": (
            "residents/desktop-watch-square-1.jpg",
            "residents/square.jpg",
            "Remy carries a clock past Bellwater’s fountain. Mira takes the path beside the duck fountain in Aldersee.",
        ),
    },
    ("e05", 6): {
        "day": (
            "ride/desktop-light-day.jpg",
            "ride/desktop-light-day.jpg",
            "From each footbridge, look at the paving, clock and trees. These desktop views come just before the first press of N.",
        ),
        "night": (
            "ride/desktop-light-night.jpg",
            "ride/desktop-light-night.jpg",
            "One press of N, with the cameras still. Bellwater switched on 83 lamps and lowered the sun below the horizon. Aldersee dimmed the sun and sky and lit the route with lanterns.",
        ),
        "walk": (
            "ride/desktop-light-walk.jpg",
            "ride/desktop-light-walk.jpg",
            "After switching back to daylight and then to night again, the visitors walked toward the fountains. The keyboard walk covered 10.84 m in Bellwater and 7.37 m in Aldersee.",
        ),
        "above": (
            "ride/desktop-high-night.jpg",
            "ride/desktop-high-night.jpg",
            "From the in-game overview, light picks out the roads through Bellwater’s trees and the bridges, fountain and waterfront in Aldersee.",
        ),
    },
    ("e05", 7): {
        "roles": (
            "hunt-b/start-1.jpg",
            "hunt/player-1/start.jpg",
            "Both portrait players start on the bridge with the Sun clue. Their partners have the Moon clue.",
        ),
        "first": (
            "hunt-b/collect-1-2.jpg",
            "hunt/player-2/collect-1.jpg",
            "The Moon player is still on the bridge when the partner finds the Sun. Look for 1/2 on each screen.",
        ),
        "together": (
            "hunt-b/collect-2-2.jpg",
            "hunt/player-2/collect-2.jpg",
            "The Moon player makes the second pickup. The counter reads 2/2 near the weaver in Bellwater and the inn in Aldersee.",
        ),
        "again": (
            "hunt-b/replay-1.jpg",
            "hunt/player-1/replay.jpg",
            "Both scores return to 0/2. The Bellwater player now has the Moon clue. The Aldersee player keeps the Sun clue.",
        ),
    },
    ("l01", 1): {
        "guest": (
            "action/landscape-overview.jpg",
            "action/landscape-overview.jpg",
            "Both players tapped Overview in a landscape phone emulator. The guest at Gannet Rock shows the sea and sky missing from the editor overview. The host gives it a smaller game area.",
        ),
        "door": (
            "action/portrait-pier-to-gallery-2.jpg",
            "touch-portrait/inside.jpg",
            "Both players approached on foot from the pier. At Gannet Rock keep pushing the pad to climb. At Kestrel Head tap Climb stairs.",
        ),
        "stairs": (
            "action/portrait-pier-to-gallery-5.jpg",
            "touch-portrait/flight-72.jpg",
            "Partway up each spiral in a phone emulator. The controllers guide both climbs. Gannet Rock responds to the stick. Kestrel Head lets the player turn back with a tap.",
        ),
        "balcony": (
            "action/portrait-pier-to-gallery-7.jpg",
            "touch-portrait/balcony.jpg",
            "On the outer platforms looking toward the piers. Both touch walks began below, with no camera jump to the top.",
        ),
        "obstruction": (
            "phone/landscape-walk-turn.jpg",
            "phone/landscape-walk-turn.jpg",
            "First landscape gestures using software rendering. A host offer covered the pad at Gannet Rock. Neither position nor heading changed there. The accelerated repeats worked in both games.",
        ),
    },
    ("e03", 10): {
        "day": (
            "action/landscape-light-day.jpg",
            "action/landscape-light-day.jpg",
            "The two festival bridges by day. Both are live player views in landscape phone emulation. The host gives Bellwater a smaller game area.",
        ),
        "night": (
            "action/landscape-light-night.jpg",
            "action/landscape-light-night.jpg",
            "After a tap on Night, the bridge lamps in Bellwater and the house windows in Val Fiora light up. Both players could return to daylight.",
        ),
        "finish": (
            "visitors-b/collect-2-1.jpg",
            "hunt/player-1/collect-2.jpg",
            "Both players found their prizes. The first screen in each world shows 2 of 2 prizes collected. The records include the other players’ views and the earlier missed approach.",
        ),
    },
    ("e03", 9): {
        "sun": (
            "hunt/peer-2-2.jpg",
            "hunt/player-2/peer-2.jpg",
            "The second player watches the orange Sun visitor cross the bridge. In Val Fiora the resident in yellow is walking in the opposite direction.",
        ),
        "moon": (
            "hunt/peer-3-1.jpg",
            "hunt/player-1/peer-3.jpg",
            "Now the second player moves. Look for the blue Moon visitor on the right of each portrait screen.",
        ),
        "ahead": (
            "hunt/peer-4-1.jpg",
            "hunt/player-1/peer-4.jpg",
            "The Moon visitor has walked further down the bridge. Both observers stayed still. The paired records include the position reported by the walking player and the position the other player saw.",
        ),
    },
    ("e03", 8): {
        "district": (
            "quay/approach.jpg",
            "court/district.jpg",
            "Lantern Quay and Copper Court. The first is a fixed editor camera on the boardwalk, facing the tower. The second follows a walk from the original entrance to the lantern gate.",
        ),
        "workshops": (
            "quay/loft.jpg",
            "court/pottery-door.jpg",
            "A sailmaker and a pottery workshop. Both districts have three new buildings connected by a walk from the original village. See the district check for all three interiors and the controller routes.",
        ),
    },
    ("e03", 7): {
        "sun": (
            "hunt/reach-1-1.jpg",
            "hunt/player-1/reach-1.jpg",
            "Player one. Each portrait guest has walked to a Sun pickup. In Bellwater the Sun is beside the bakery. In Val Fiora the Sun is on the path to the mill. Both scores are 0 of 2 prizes collected.",
        ),
        "moon": (
            "hunt/reach-2-2.jpg",
            "hunt/player-2/reach-2.jpg",
            "Player two. The landscape guests see 1 of 2 prizes collected after their partners took the Sun. They can now collect the Moon. The Virtual Matter host overlaps a top control in this layout.",
        ),
        "finish": (
            "hunt/collect-2-1.jpg",
            "hunt/player-1/collect-2.jpg",
            "Back on the first screens. Both players now see 2 of 2 prizes collected. The tests used two live guests on the hosted engine and two browsers connected by the registered local relay for Three.js.",
        ),
    },
    ("e03", 6): {
        "day": (
            "action/landscape-light-day.jpg",
            "action/landscape-light-day.jpg",
            "Before the tap. Both players are at the town entrance in landscape. The hosted player has a smaller game surface.",
        ),
        "night": (
            "action/landscape-light-night.jpg",
            "action/landscape-light-night.jpg",
            "At the same camera poses after tapping Night. In Bellwater 63 native lamps switched on. Val Fiora sampled a light field built from 151 sources. The values describe different techniques and cannot be compared as scores.",
        ),
    },
    ("e03", 5): {
        "people": (
            "action/landscape-people-first.jpg",
            "residents/watch.jpg",
            "From the bridge. The baker and post carrier in Bellwater are made of eight editable voxel parts each. Ada in Val Fiora has a yellow coat and a navy cap. The images use the hosted phone player and a desktop camera.",
        ),
        "later": (
            "action/landscape-people-later.jpg",
            "residents/later.jpg",
            "Later in the same views. The two residents pass the camera in Bellwater. In Val Fiora the baker follows the courier. The elapsed times differ. The measurements below show position changes for each resident.",
        ),
    },
    ("e03", 4): {
        "boarding": (
            "phone3/landscape-board.jpg",
            "ride2-landscape/board.jpg",
            "Boarding by touch in landscape. The first player can switch between an outside view and the coach. The second player looks across the platform at the ticket clerk.",
        ),
        "ride": (
            "phone3/landscape-start-train.jpg",
            "ride2-landscape/away.jpg",
            "During the ride. The exterior camera follows the voxel locomotive. The second view faces west from inside the coach. The measured player journeys were 15.75 m and 21 m.",
        ),
    },
    ("e03", 3): {
        "tunnels": (
            "routes/junction.jpg",
            "tunnels/weaver-hall.jpg",
            "Under the town. The first is a fixed diagnostic camera in the voxel scene. The second is a player view after a keyboard walk. Review the route traces below to check how each building connects.",
        ),
    },
}


def feature_views(row):
    return FEATURES.get((row["slot"], row["turn"]), {})


def feature_asset(row, key):
    return feature_views(row)[key][0 if row["kind"] == "vm" else 1]


def figure(row, nmax, views):
    root = shots(row)
    title = label(row["title"])
    side = row["kind"]
    first = views[0]
    alt = f"{title}, {first} view after request {row['turn']}"
    name = ARM[side]
    if side == "vm" and row["slot"] in ("e01", "e02"):
        name += " · polygon scenery"
    if row["slot"] in PLANS["pairs"]:
        medium = row["review"]["requirements"]["medium"]["outcome"]
        name += (" · voxels " if side == "vm" else " · geometry ") + medium
    a = title
    retained = f"<span><b>{retention_text(row)}</b> retained</span>" if row["turn"] > 1 else ""
    controls = e(row["guide"])
    has_dismiss_tip = "×" in controls and "close" in controls.lower()
    if side == "vm" and row["slot"] != "e01" and not has_dismiss_tip:
        controls += (
            " Tap its × to close it."
            if controls.endswith("the app prompt can cover Walk.")
            else " If the app notice covers the stick, tap its × to close it."
        )
    if row.get("play"):
        latest = nmax if side == "vm" else row["turn"]
        evolving_live = (
            side == "vm" and row["slot"].startswith("e") and row["slot"] in PLANS["pairs"] and nmax < 10
        )
        stamp = "Play live" if evolving_live else ("Play latest" if latest != row["turn"] else "Play")
        play = f'<a target="_blank" rel="noopener noreferrer" href="{e(row["play"])}" class="button">{stamp} <span aria-hidden="true">↗</span><span class="sr">{a}</span></a>'
        if latest != row["turn"]:
            controls = "The live editor serves the latest version. This earlier snapshot is archived below."
        elif evolving_live:
            controls += " The live editor can show work in progress. The images and downloads preserve the scored version."
    else:
        play = '<span class="notice">No public player</span>'
    paths = " ".join(
        f'data-path-{layout}="{e(phone_asset(row, layout))}"'
        for layout in ("landscape", "portrait")
        if phone_asset(row, layout)
    )
    for key in feature_views(row):
        if key in views:
            paths += " data-path-" + key + '="' + e(feature_asset(row, key)) + '"'
    return f'''<figure {paths} data-dir="{root}" data-overview="{a}, overview, request {row["turn"]}" data-arrival="{a}, arrival, request {row["turn"]}">
 <a class="full" target="_blank" rel="noopener" href="{root}/{first}.jpg" aria-label="Open full image. {alt}"><img width="1280" height="720" src="{root}/{first}.jpg" alt="{alt}" loading="lazy"></a>
 <figcaption><h3 data-name hidden>World</h3><div data-identity><div class="row"><div><div class="label">{name}</div><h3>{a}</h3></div>{play}</div>
 <div class="signal"><span><b>{count_text(row)}</b> verified</span><span><b>{creator_time(row)}</b> creator</span>{retained}</div>
 <p>{controls}</p><div class="links"><a download href="{root}/source.zip">Source ZIP</a><a href="{root}/prompt.txt">Prompt</a><a download href="{root}/activity.csv">Activity CSV</a><a href="{root}/result.json">Record</a></div></div></figcaption></figure>'''


REVIEW_NOTES = record(PHASE / "REVIEW_NOTES.json")


# PURPOSE: state the unit of the two-prize game score ("0 of 2 prizes
# collected") when archived observations show a bare 0/2, 1/2 or 2/2 ratio,
# without editing the recorded result.json files.
def with_units(text):
    return (
        text.replace("0/2", "0 of 2 prizes collected")
        .replace("1/2", "1 of 2 prizes collected")
        .replace("2/2", "2 of 2 prizes collected")
    )


# PURPOSE: show corrections against an exact archived observation without
# rewriting it, adding the prize unit to bare score ratios.
def observation(row, key, item):
    """Show corrections against an exact archived observation without rewriting it."""
    for note in REVIEW_NOTES:
        if all(row[k] == note[k] for k in ("slot", "turn", "kind")) and key == note["requirement"]:
            if (
                item["observation"] != note["original"]
                or item["outcome"] != note["outcome"]
                or row["review"]["evidence_digest"][note["measurement"]] != note["sha256"]
            ):
                raise ValueError("Review note does not match the recorded observation")
            return (
                e(with_units(note["observation"]))
                + "</p><p><strong>Correction</strong> · "
                + e(note["reason"])
                + f' <a href="{shots(row)}/result.json">Original record</a>'
            )
    return e(with_units(item["observation"]))


def requirements(row):
    root = shots(row)
    summary = row["review"]
    cards = ""
    for k, v in summary["requirements"].items():
        cls, icon, title = STATES[v["outcome"]]
        lists = v["evidence"]
        proof = "".join(
            f'<a href="{root}/{quote(uri)}" target="_blank" rel="noopener">{e(uri if sum(Path(t).name == Path(uri).name for t in lists) > 1 else Path(uri).name)}</a>'
            for uri in lists
        )
        tidied = LABELS.get(k, k.replace("-", " ").title())
        cards += f"""<div class="check"><div class="row"><strong>{tidied}</strong><span class="tag {cls}">{icon} {title}</span></div><p>{observation(row, k, v)}</p><div class="links attachments">{proof}</div></div>"""
    return f'<div><h3>{ARM[row["kind"]]}</h3><p class="caption">{e(summary["limits"])}</p><hr style="border:0;border-top:1px solid var(--edge);margin:16px 0">{cards}</div>'


def measurements(duo):
    def metric(label, f):
        return [label] + [str(f(r)) for r in duo]

    def size(r, key):
        return number(r["review"]["measurements"]["source_diff"].get(key, 0))

    def stop(row):
        session = row["session"]
        if row.get("interruption"):
            return "Recorder interrupted · disk full"
        if session["timeout"]:
            return "Time limit"
        if row["slot"] == "e04" and row["turn"] == 6 and session.get("exit") == 1:
            return "Workspace credit limit"
        exit_code = session.get("exit")
        if exit_code is None:
            return "Unknown"
        return "Normal return" if exit_code == 0 else f"Exit code {exit_code}"

    rows = [
        metric("Requirements verified", count_text),
        metric("Previously verified and retained", retention_text),
        metric("Lost or broken features", lambda r: r["review"]["counts"]["changes"].get("regression", 0)),
        metric(
            "Previously verified, now unclear",
            lambda r: r["review"]["counts"]["changes"].get("verification gap", 0),
        ),
        metric("Current unverified checks", lambda r: repeated(r, "unverified")),
        metric("Potential passes including unknowns", lambda r: repeated(r, "upper")),
        metric("Creator time", creator_time),
        metric("How the session ended", stop),
        metric(
            "Token data may be incomplete",
            lambda r: "Yes" if not warm(r) or "partial" in (r["usage"].get("source") or "") else "No",
        ),
        metric("Tool actions", lambda r: number(r["session"]["actions"])),
        metric("Tool errors or nonzero exits", lambda r: number(r["session"]["tool_failures"])),
        metric("Screenshots returned", lambda r: number(r["session"]["screenshots"])),
        metric("Distinct usage updates", lambda r: number(r.get("usage", {}).get("usage_updates"))),
        metric("Input tokens", lambda r: number(warm(r).get("input_tokens"))),
        metric("Of which cached", lambda r: number(warm(r).get("cached_input_tokens"))),
        metric("Output tokens", lambda r: number(warm(r).get("output_tokens"))),
        metric("Lines in saved custom code", lambda r: size(r, "current_custom_lines")),
        metric("Lines added to new files", lambda r: size(r, "inserted_in_new_files")),
        metric("Lines added to existing code", lambda r: size(r, "added_in_existing")),
        metric("Lines removed", lambda r: size(r, "deleted")),
        metric("Existing files changed", lambda r: size(r, "edited_files")),
    ]
    if duo[0]["turn"] == 1:
        rows[4:4] = [
            metric("Setup time", lambda r: duration(r["setup_seconds"])),
            metric(
                "First observed result by", lambda r: duration(r.get("early_capture", {}).get("by_seconds"))
            ),
            metric(
                "First observed control response by",
                lambda r: duration(r.get("early_input", {}).get("by_seconds")),
            ),
        ]
    return matrix(["This request", "Virtual Matter", "Three.js"], rows)


def replication(r, folder):
    root = shots(r)
    name = ARM[r["kind"]]
    sealed = folder / "verified-mirror.json"
    fresh = folder / "clean-rebuild.json"
    bits = []
    if r["kind"] == "vm":
        bits.append(
            "Use your own fresh Virtual Matter project on the registered engine version. Start with the generated guide or construction script. The source archive omits provider assets, starter scene copies, project metadata and account state. The live link, where available, opens the latest state of this world."
        )
        if sealed.exists():
            x = json.loads(sealed.read_text())
            if x["fetch_succeeded"] and x["overlapping_paths"]:
                bits.append(
                    f'<a href="{root}/verified-mirror.json">After a project fetch</a>, {x["matched"]} of {x["overlapping_paths"]} overlapping generated files matched the submitted bytes. This check covers files with the same path in both snapshots.'
                )
    else:
        bits.append(
            "Extract the reviewed source archive into a new directory. Serve its dist folder with a loopback web server. The published viewer restricts storage and network traffic. For a fresh build install the locked packages with <code>npm ci --ignore-scripts</code> and follow the build instructions in the archive."
        )
        if fresh.exists():
            x = json.loads(fresh.read_text())
            match = sum(q["rebuilt"] == q["submitted"] for q in x["files"].values())
            bits.append(
                f'In a clean directory, <a href="{root}/clean-rebuild.json">an independent rebuild</a> reproduced {match} of {len(x["files"])} served files byte for byte.'
            )
    if r.get("early_input"):
        q = r["early_input"]
        links = " · ".join(
            f'<a href="{root}/{e(step["file"])}">{duration(step["by_seconds"])}</a>'
            if step["file"] in r["review"]["evidence_digest"]
            else f"{duration(step['by_seconds'])} (frame withheld for account privacy)"
            for step in q["steps"]
        )
        bits.append(
            f"First documented control response by {duration(q['by_seconds'])}. {e(q['observation'])} {links}"
        )
    evidence = r["review"]["evidence_digest"]
    extra = ""
    for k, v in [
        ("first.jpg", "Early frame"),
        ("motion.json", "Input record"),
        ("changes.json", "File changes"),
        ("render.json", "Render data"),
        ("usage.json", "Token reconciliation"),
        ("progress/timing.json", "First views in order"),
        ("phone/touch-observed.json", "Touch events on the page and in the game"),
        ("phone/targets.json", "Walking pad after reset"),
        ("phone-resume/touch.json", "Landscape replay after the interruption"),
        ("phone-resume/touch-observed.json", "Landscape replay touch events"),
        ("phone-resume/targets.json", "Landscape walking pad after reset"),
        ("accelerated/targets.json", "Walking pad after reset with graphics acceleration"),
        ("passage/positions.csv", "Tunnel route"),
        ("passage/overhead.csv", "Overhead surfaces"),
        ("station/lines.json", "Station sample positions"),
        ("station/initial.csv", "Station, track and carriage"),
        ("axles/initial.csv", "Wheels from the platform side"),
        ("precise/touch.json", "Phone route with shorter swipes"),
        ("summon/touch.json", "First walk toward Pine Point"),
        ("summon-b/touch.json", "Missed waypoints on the second walk"),
        ("summon-c/touch.json", "Third walk to the north platform"),
        ("summon-measure/touch.json", "Repeat to track the moving surfaces"),
        ("street/touch.json", "Street view approach"),
        ("station/initial-intersections.json", "First four surfaces on each station probe"),
        ("ride/touch.json", "Desktop train journey"),
        ("residents/samples.json", "Character movement"),
        ("residents-server/samples.json", "Sightlines from the bridge"),
        ("revisit/plan.json", "Repeated road measurements"),
        ("syntax/parse-22.json", "Script syntax check"),
        ("ray-controls/plan.json", "Guest and server controls"),
        (
            "landscape-repeat/illumination/landscape.json",
            "Landscape lighting after the reviewer interruption",
        ),
        ("platform/touch.json", "Portrait railway visit with the current controls"),
        ("notice/touch.json", "Walking before and after closing the notice"),
        ("notice/targets.json", "Touch targets around the walking pad"),
        ("notice/touch-observed.json", "Host and game events during the notice check"),
        ("lamps/plan.json", "Lamppost sample locations"),
        ("lamps/fixture.csv", "First surfaces on posts and lamps"),
        ("lamps/identities.json", "Objects at the lamp samples"),
        ("notice-b/portrait-attempt-2.jpg", "Walking pad behind the app notice"),
        ("notice-b/portrait-close-offer.jpg", "Walking pad after closing the notice"),
        ("notice-b/portrait-attempt-3.jpg", "Position after the same swipe"),
        ("notice-b/touch.json", "Repeat with a verified close button"),
        ("notice-b/targets.json", "Walking pad during the repeat"),
        ("notice-b/touch-observed.json", "Host and game events during the repeat"),
        ("ride/illumination/desktop.json", "Keyboard lighting test"),
        ("phone/illumination/portrait.json", "Portrait lighting test"),
        ("phone/illumination/landscape.json", "Landscape lighting test"),
        ("accelerated/illumination/portrait.json", "Portrait lighting with graphics acceleration"),
        ("accelerated/illumination/landscape.json", "Landscape lighting with graphics acceleration"),
        ("accelerated/touch.json", "Accelerated phone replay"),
        ("accelerated/touch-observed.json", "Touch events with graphics acceleration"),
        ("walk/overhead.depth.npy.gz", "Depth buffer"),
        ("walk/overhead.depth.json", "Depth metadata"),
    ]:
        if k in evidence and (
            r["slot"] == "e05"
            or not k.startswith(
                (
                    "lamps/",
                    "notice-b/",
                    "platform/",
                    "notice/",
                    "landscape-repeat/",
                    "accelerated/illumination/",
                    "phone/illumination/",
                    "syntax/",
                    "ray-controls/",
                    "residents-server/",
                    "revisit/",
                    "residents/",
                    "passage/",
                    "station/",
                    "axles/",
                    "ride/",
                    "summon/",
                    "summon-b/",
                    "summon-c/",
                    "summon-measure/",
                    "precise/",
                    "street/",
                )
            )
        ):
            extra += f'<a href="{root}/{k}">{v}</a>'
    if "phone/touch.json" in evidence:
        extra += f'<a href="{root}/phone/touch.json">Phone gesture log</a>'
    if "initial-ray/corridor.json" in evidence:
        extra += f'<a href="{root}/initial-ray/corridor.json">Walking measurements</a>'
    elif "walk/corridor.json" in evidence:
        extra += f'<a href="{root}/walk/corridor.json">Walking measurements</a>'
    if "recovery.json" in evidence:
        extra += f'<a href="{root}/recovery.json">Development incidents</a>'
    if r["kind"] == "three" and r["slot"] == "e03" and r["turn"] == 7:
        extra += '<a href="https://github.com/AtomontageInc/matterbench/blob/research/phase-2-protocol/phase2/README.md#replay-both-sides-of-the-hunt">Replay both players</a>'
    if r["slot"] == "e05" and r["turn"] >= 7:
        for log in r["review"]["requirements"]["hunt"]["evidence"]:
            if log.endswith("/pair.json") and log in evidence:
                extra += f'<a href="{root}/{e(log)}">Both players’ readings</a>'
            elif log.endswith(("/player-1/events.json", "/player-2/events.json")) and log in evidence:
                visitor = 1 if "/player-1/" in log else 2
                extra += f'<a href="{root}/{e(log)}">Player {visitor} inputs</a>'
            elif log.endswith("/guest.json") and log in evidence:
                extra += f'<a href="{root}/{e(log)}">Both guests’ inputs</a>'
        if r["kind"] == "three" and r["turn"] == 7:
            extra += '<a href="https://github.com/AtomontageInc/matterbench/blob/research/phase-2-protocol/phase2/README.md#replay-the-e05-scavenger-hunt">Replay both players locally</a>'
            extra += '<a href="https://github.com/AtomontageInc/matterbench/tree/research/phase-2-protocol/phase2/supplements/e05-07">Additional Aldersee frames</a>'
        for path, label in (
            ("bells/fixture.csv", "Bells and stands"),
            ("stands/fixture.csv", "Side views of the stands"),
        ):
            if path in evidence:
                extra += f'<a href="{root}/{path}">{label}</a>'
        if r["turn"] == 7:
            for path, label in (
                ("hunt/collect-1-1.jpg", "First visit, one score recorded"),
                ("hunt/guest.json", "First visit, interrupted inputs"),
                (
                    "accelerated-c/illumination/landscape.json",
                    "Landscape lighting with graphics acceleration",
                ),
                ("accelerated-b/touch.json", "Portrait train and touch controls"),
                ("accelerated-c/touch.json", "Landscape train and touch controls"),
                ("walk-b/positions.csv", "Desktop walk after interrupted load"),
                ("accelerated-b/illumination/portrait.json", "Repeated portrait lighting check"),
                ("pass-portrait-b/actions.json", "One phone in portrait"),
                ("pass-landscape-b/actions.json", "One phone in landscape"),
            ):
                if path in evidence:
                    extra += f'<a href="{root}/{path}">{label}</a>'
    if r["slot"] == "e04" and r["turn"] >= 7:
        captured = r["review"]["requirements"]["hunt"]["evidence"]
        pairs = [p for p in captured if p.endswith("/pair.json") and p in evidence]
        for paired in pairs:
            label = "Both players’ readings"
            if paired == "replay/pair.json" and r["turn"] == 9 and r["kind"] == "vm":
                label = "Interrupted Play again check"
            extra += f'<a href="{root}/{e(paired)}">{label}</a>'
        if r["kind"] == "three":
            anchor = {9: "follow-a-second-player", 10: "repeat-the-two-player-check"}.get(
                r["turn"], "replay-the-alderbeck-hunt"
            )
            extra += f'<a href="https://github.com/AtomontageInc/matterbench/blob/research/phase-2-protocol/phase2/README.md#{anchor}">Replay both players locally</a>'
        if r["turn"] == 10:
            for path, label in [
                ("roofs/replay.csv", "Roof and wall samples"),
                ("interior-check/replay.csv", "Inside the roofs"),
                ("festival/roofs.json", "Smoke and roof samples"),
                ("festival/air.json", "Swallows and fireflies"),
                ("festival/replay.csv", "Clock and paving samples"),
                ("trains/pair.json", "Interrupted train check"),
                ("trains-b/pair.json", "Second train check"),
                ("wave/pair.json", "Shared train and gestures"),
            ]:
                if path in evidence:
                    extra += f'<a href="{root}/{path}">{label}</a>'
    if (folder / "handoff.md").is_file():
        extra += f'<a href="{root}/handoff.md">Creator handoff</a>'
    return (
        f"<div><h3>{name}</h3>"
        + "".join("<p>" + note + "</p>" for note in bits)
        + f'<div class="links">{extra}</div></div>'
    )


def section(duo, nmax, d):
    a, b = duo
    i = a["turn"]
    task = a["task"]
    shape = registration_for(a["slot"])["tasks"][task]
    entry = shape["requests"][i - 1]
    assert entry["brief_sha256"] == a["review"]["request_sha256"] == b["review"]["request_sha256"]
    common = e(entry["brief"])
    action = STEPS[i - 1] if task == "evolving" else shape["title"]
    gallery_title = action if task == "evolving" else "[[comparison.gallery_title]]"
    captions = {
        "overview": words.plain("comparison.overview"),
        "arrival": words.plain("comparison.arrival"),
    }
    views = [
        v
        for v in ["overview", "arrival"]
        if all(has_image(d / f"{i:02d}" / r["kind"], (v + ".jpg")) for r in duo)
    ]
    if views and a["slot"] != "e01":
        for orientation, dimensions in [("portrait", "390 × 844"), ("landscape", "844 × 390")]:
            if all(
                phone_asset(r, orientation)
                and has_image(d / f"{i:02d}" / r["kind"], phone_asset(r, orientation))
                for r in duo
            ):
                views.append(orientation)
                captions[orientation] = (
                    f"Phone test · {dimensions} browser viewport. These frames follow a two-finger walk and turn attempt. Host controls can reduce the game area. The checks below report actual movement and turning."
                )
    if views:
        for key, (_, __, caption) in feature_views(a).items():
            assert key.isalpha() and key.islower()
            if all(
                feature_asset(r, key) in r["review"]["evidence_digest"]
                and has_image(d / f"{i:02d}" / r["kind"], feature_asset(r, key))
                for r in duo
            ):
                views.append(key)
                captions[key] = caption
    buttons = "".join(
        f'<button type="button" aria-pressed="{"true" if j == 0 else "false"}" data-view="{v}" data-note="{e(captions[v])}">{v.title()}</button>'
        for j, v in enumerate(views)
    )
    if views:
        gallery = f'''<div class="feature" data-gallery><div class="row heading"><h2>{gallery_title}</h2><div class="switch" data-switch data-count-views="{len(views)}" role="group" aria-label="Camera views, interactions and phone tests">{buttons}</div></div>
  <div class="pair">{"".join(figure(r, nmax, views) for r in duo)}</div><p data-caption aria-live="polite" class="caption">{e(captions[views[0]])}</p>
  <button type="button" class="blind" data-mask aria-pressed="false">[[comparison.blind]]</button></div>'''
    else:
        gallery = (
            "<h2>" + action + '</h2><p>No common view was captured for this turn.</p><div class="pair">'
        )
        for r in duo:
            root = shots(r)
            paths = list(sorted((d / f"{i:02d}" / r["kind"]).glob("*.jpg")))
            thumb = (
                f'<a class="full" href="{root}/{paths[0].name}"><img src="{root}/{paths[0].name}" alt="Available frame from {e(r["title"])}"></a>'
                if paths
                else "<p>Capture missing</p>"
            )
            gallery += f'<figure><h3>{ARM[r["kind"]]}</h3>{thumb}<figcaption><div class="links"><a href="{root}/result.json">Review</a><a href="{root}/source.zip">Source ZIP</a></div></figcaption></figure>'
        gallery += "</div>"
    prior = ""
    if i > 1:
        prior = "<p>[[comparison.retention]]</p>"

    def guide_link(r):
        if not r.get("amendment", {}).get("skill_available"):
            return ""
        return (
            f'<a href="/phase2/benchmarks/iterated-scene/#guide-{r["slot"]}-{i}">[[comparison.request_guides]]</a>'
        )

    observations = "".join(
        f'<div><h3>{ARM[r["kind"]]}</h3><p>{e(r["review"]["development_notes"])}</p><p>{e(r["review"]["visual_notes"])}</p><div class="links"><a href="{shots(r)}/session.json">Session metrics</a><a href="{shots(r)}/source.json">Source manifest</a><a href="{shots(r)}/sha256.txt">Checksums</a>{guide_link(r)}</div></div>'
        for r in duo
    )
    original = ""
    if a["slot"] != "e01":

        def subset(r):
            reqs = [
                v for k, v in r["review"]["requirements"].items() if k not in ("touch", "medium", "polish")
            ]
            touch = r["review"]["requirements"]["touch"]["outcome"]
            geometry = r["review"]["requirements"].get("medium")
            return (
                f"{sum(x['outcome'] == 'verified' for x in reqs)} of {len(reqs)} world checks verified · phone controls {touch}"
                + (" · native construction " + geometry["outcome"] if geometry else "")
            )

        original = (
            '<p class="sub">Virtual Matter &nbsp; '
            + subset(a)
            + "<br>Three.js &nbsp; "
            + subset(b)
            + "</p>"
        )
    if a["slot"] == "e05" and i in (1, 7) and all(r.get("interruption") for r in duo):
        links = "".join(
            f'<a href="{shots(r)}/recovery.json">{ARM[r["kind"]]} timing record</a>' for r in duo
        )
        reason = "comparison.e05_interruption" if i == 1 else "comparison.e05_hunt_interruption"
        original += (
            f'<aside class="call"><p>{words.html(reason)}</p><div class="links">{links}</div></aside>'
        )
    if a["slot"] == "e04" and i == 6:
        original += '<aside class="call"><p>[[comparison.e04_lighting]]</p></aside>'
    if a["slot"] == "e04" and i == 7:
        original += '<aside class="call"><p>[[comparison.e04_hunt]]</p></aside>'
    if a["slot"] == "e04" and i == 8:
        original += '<aside class="call"><p>[[comparison.e04_district]]</p></aside>'
    if a["slot"] == "e04" and i == 9:
        original += '<aside class="call"><p>[[comparison.e04_visitors]]</p></aside>'
    if a["slot"] == "e04" and i == 10:
        original += '<aside class="call"><p>[[comparison.e04_harvest]]</p></aside>'
    return f'''<article data-stage data-step="{action}" id="stage-{i}">{gallery}{original}
 <p class="brief"><b>Shared request</b> &nbsp; {e(entry["brief"].split(chr(10))[0])}</p>
 <div class="proof"><details><summary>[[comparison.details]]</summary><p class="brief-text">{common}</p><p>[[comparison.intro]]</p></details>
 <details><summary>[[comparison.results]]</summary>{prior}<div class="pair">{"".join(requirements(r) for r in duo)}</div></details>
 <details><summary>[[comparison.work]]</summary><div class="split"><div>{measurements(duo)}</div><div><h3>[[comparison.numbers]]</h3>
 <p>Counts describe this request only. On resumed threads the evaluator checks the difference in totals against the sum of new usage records. Repeated context is included. See the <a href="https://github.com/openai/codex/blob/rust-v0.178.0/codex-rs/exec/src/event_processor_with_jsonl_output.rs#L669-L685">Codex CLI token counters</a>. A usage update is only a proxy for an inference call. Output counters can be absent on a timeout. No incremental API purchase was made. Subscription expense, equivalent API price and attributable hosting expense are unknown.</p>
 <p>[[comparison.actions]]</p><p>[[comparison.unknown]]</p></div></div></details>
 <details><summary>[[comparison.creator]]</summary><div class="pair">{observations}</div></details>
 <details><summary>[[comparison.reproduce]]</summary><p>[[comparison.replay]]</p><div class="pair">{"".join(replication(r, d / f"{i:02d}" / r["kind"]) for r in duo)}</div></details></div></article>'''


def map_figure(data, arm):
    hist = []
    i = 0 if arm == "vm" else 1
    final = data[-1][i]["review"]["requirements"]
    for key in final:
        label = LABELS.get(key, key.replace("-", " ").title())
        cells = ""
        for j, duo in enumerate(data, 1):
            mark = duo[i]["review"]["requirements"].get(key)
            if not mark:
                cells += '<td><span aria-label="Before introduction">·</span></td>'
                continue
            cls, icon, title = STATES[mark["outcome"]]
            t = f"{ARM[arm]} · {label} · Request {j} · {title}"
            cells += f'<td class="{cls}"><a href="#stage-{j}" data-jump="{j}" title="{t}" aria-label="{t}">{icon}</a></td>'
        hist.append(f'<tr><th scope="row">{label}</th>{cells}</tr>')
    head = "".join(f'<th scope="col">{n}</th>' for n in range(1, len(data) + 1))
    return f'<div><h3>{ARM[arm]}</h3><table aria-label="Functional retention in {ARM[arm]}"><thead><tr><th scope="col">Request</th>{head}</tr></thead><tbody>{"".join(hist)}</tbody></table></div>'


def project_totals(slot, directory):
    """Show initial progress and whole-project denominators for a completed town."""
    compare = runpy.run_path(str(PHASE / "compare.py"))["compare"]
    totals = compare(directory, [slot])
    results = totals["creations"]
    validate(
        [r["arm"] for r in results] == list(ARM) and all(r["turn"] == 10 for r in results),
        "Incomplete towns",
    )

    def row(label, measure):
        return [label] + [e(str(measure(r))) for r in results]

    # PURPOSE: state numerator, denominator and unit for one comparison metric.
    def fraction(a, b, unit="checks"):
        return f"{a} of {b} {unit}" if b else "—"

    def count(k):
        return lambda r: number(r[k])

    def timing(k):
        return lambda r: duration(r[k])

    headings = ["Across ten requests", "Virtual Matter", "Three.js"]
    scores = [
        row("Final world features", lambda r: fraction(r["world_verified"], r["world_applicable"])),
        row(
            "Final checks including phone and construction",
            lambda r: fraction(r["verified"], r["applicable"]),
        ),
        row("Versions passing the phone check", lambda r: fraction(r["touch_verified_states"], r["turn"], "versions")),
        row("Versions passing construction", lambda r: fraction(r["medium_verified_states"], r["turn"], "versions")),
        row("Prior checks verified again", lambda r: fraction(r["retained"], r["previous"])),
        row("Regressions", count("regressions")),
        row("Gaps in verification after a pass", count("verification_gaps")),
    ]
    work = [
        row("First visible result by", timing("visible_by_s")),
        row("First response to controls by", timing("response_by_s")),
        row("Total creator time", lambda r: recorded(r["creator_s"], r.get("creator_s_lower_bound"))),
        row("Interrupted recordings", lambda r: r.get("recording_interruptions", 0)),
        row("Time with a tool running", timing("tool_wall_s")),
        row("Sessions reaching the limit", lambda r: fraction(r["time_limits"], r["turn"], "versions")),
        row("Failed calls or nonzero exits", lambda r: fraction(r["failure_actions"], r["actions"], "actions")),
        row("Changes after inspection", count("changes_after_inspection")),
        row("Lines added or removed in prior code", count("changed_lines_in_prior_files")),
        row("Lines of custom code at the end", count("custom_lines")),
        row("Observed output tokens", count("output_tokens")),
        row("Possible gaps in token data", lambda r: "Yes" if r["partial_usage"] else "No"),
    ]
    return (
        '<section id="project" class="block"><h2>[[comparison.series_title]]</h2>'
        '<p>[[comparison.series_intro]]</p><div class="pair"><div>'
        + matrix(headings, scores)
        + '<p class="sub">[[comparison.series_retention]]</p></div><div>'
        + matrix(headings, work)
        + '</div></div><p class="sub">[[comparison.series_effort]]</p><p class="sub">'
        + words.html("comparison.series_method", slot=slot)
        + "</p></section>"
    )


# PURPOSE: render one recorded town comparison page from the paired evidence;
# request labels state "Request N of M requests" and result links use the new
# benchmark URLs.
def build_pair(slot, directory, start=1):
    d = directory / slot
    numbers = sorted(int(p.name) for p in d.iterdir() if p.is_dir() and p.name.isdigit())
    assert numbers == list(range(1, len(numbers) + 1))
    data = [
        [json.loads((d / f"{n:02d}" / arm / "result.json").read_text()) for arm in ARM] for n in numbers
    ]
    size = len(data)
    a, b = data[0]
    task = a["task"]
    name = PLANS["tasks"][task]["title"]
    cid = slot.upper()
    assert a["slot"] == b["slot"] == slot
    for i, (r, s) in enumerate(data, 1):
        assert r["turn"] == s["turn"] == i and r["slot"] == s["slot"] == slot
    title = f"{name} · Comparison {cid}"
    description = words.plain("comparison.description")
    start = min(start, size)
    planned = len(STEPS) if task == "evolving" else 1
    introtext = (
        words.html("comparison.evolving_intro", vm=a["title"], three=b["title"])
        if task == "evolving"
        else words.html(f"comparison.{task}_intro")
    )
    output = intro(
        f"Phase 2 &nbsp; / &nbsp; {PLANS['tasks'][task]['number']} &nbsp; / &nbsp; Comparison {cid}",
        name,
        introtext,
        [
            "Model · " + e(a["model"]) + " · high reasoning",
            "Harness · " + e(a["cli"]),
            "Context and output caps · unrecorded",
            f"{size} of {planned} requests published per world"
            if task == "evolving"
            else "One brief per world",
            "30 min initial build · 10 min per change"
            if task == "evolving"
            else "Up to 30 minutes per creator",
        ],
    )
    if slot == "e01":
        output += '<aside class="call"><p class="label">Earlier keyboard study · four of ten requests</p><p>[[comparison.never_pool]]</p></aside>'
    if slot == "e02":
        output += '<aside class="call"><p class="label">Earlier phone study · four of ten requests</p><p>[[comparison.mobile_note]]</p></aside>'
    if slot in ("e01", "e02"):
        output = (
            output.removesuffix("</aside>")
            + '<p class="sub"><strong>'
            + e(a["title"])
            + ' uses polygon scenery in Virtual Matter.</strong> The original prompts allowed mesh construction. The original checks measure play and features. <a href="/phase2/voxel/#evidence">Inspect the house probes and the revised voxel requirement</a>.</p></aside>'
        )
    else:
        output += '<p class="sub">The briefs require editable voxels in Virtual Matter and editable Three.js geometry in the browser. <a href="/phase2/voxel/">Construction checks</a>.</p>'
    if slot in ORDER:
        setup = benchmarks["API"]["amendment"](a)
        output += f'<p class="sub">Setup · {benchmarks["label"](setup)} · <a href="/phase2/benchmarks/iterated-scene/">Compare all scene trials</a></p>'
        if "amendment" in a:
            indexed = a["amendment"]["skill_available"]
            opened = sum(x["received"] for step in data for x in step[0]["amendment"]["skill_reads"])
            note = (
                f"{opened} successful guide requests including index lookups."
                if indexed
                else "The project used its original documentation."
            )
            output += f'<p class="sub">Virtual Matter stills include a two-second wait. {note} <a href="{GH}/indexed">Creator tools and method</a></p>'
            if indexed:
                output += '<p class="sub"><a href="/phase2/benchmarks/iterated-scene/#guide-use">[[comparison.guide_use]]</a></p>'
            if task in ("lighthouse", "village"):
                output += '<p class="sub"><a href="/phase2/benchmarks/iterated-scene/#documentation">Compare indexed and original guides on this brief</a></p>'
    if slot == "e04":
        output += '<aside class="call"><p>[[comparison.e04_pause]]</p></aside>'
    if task == "evolving" and size == 10 and slot in ORDER:
        output += f'<div class="links"><a class="button" href="/phase2/review/{slot}/">Compare the final revision without labels</a><a href="#project">Totals for all ten requests</a></div>'
    output += f'<section data-history data-start="{start}" data-planned="{planned}" aria-label="Paired creations">'
    if size > 1:
        ticks = "".join(
            f'<button type="button" data-tick="{n}" title="{STEPS[n - 1]}" aria-label="Request {n}. {STEPS[n - 1]}">{n}</button>'
            for n in numbers
        )
        output += f'''<div class="stages"><div class="row"><div><span class="label" data-count>Request {start} of {planned} requests</span><output for="sequence" aria-live="polite">{STEPS[start - 1]}</output></div><div class="arrows"><button type="button" data-move="-1" aria-label="Previous request">←</button><button type="button" data-move="1" aria-label="Next request">→</button></div></div>
  <input id="sequence" aria-label="Select a saved request" data-sequence type="range" min="1" max="{size}" step="1" value="{start}"><div class="ticks">{ticks}</div></div>'''
    output += "".join(section(duo, size, d) for duo in data) + "</section>"
    if size > 1:
        output += (
            """<section id="retention" class="block"><h2>[[comparison.retained]]</h2><p>[[comparison.legend]]</p><div class="key"><span class="v">✓ Verified</span><span class="p">~ Partial</span><span class="f">× Failed</span><span class="u">? Unverified</span><span class="b">○ Awaiting review</span></div>
  <div class="pair heatmap">"""
            + "".join(map_figure(data, k) for k in ARM)
            + "</div></section>"
        )
    if slot in ORDER and task == "evolving" and size == 10:
        output += project_totals(slot, directory)
    output += f'''<section class="block"><h2>[[comparison.about]]</h2><p>[[comparison.method]]</p>
 <div class="links"><a href="/phase2/protocol/">Scoring protocol</a><a href="{GH}">Run the experiment</a><a href="/phase2/calibration/">Calibration builds</a><a href="/">All results</a></div></section>'''
    root = "/phase2/results/" + slot + "/"
    cover = (
        root + "01/vm/overview.jpg"
        if has_image(d / "01/vm", "overview.jpg")
        else "/phase2/calibration/vm/overview.jpg"
    )
    body = timeline_view(title, description, output, root, cover)
    if slot != "e01":
        url = "/phase2/mobile/" if slot == "e02" else "/phase2/voxel/"
        body = body.replace('href="/phase2/protocol/"', 'href="' + url + '"')
    if slot in ("e01", "e02"):
        rules = "protocol" if slot == "e01" else "mobile"
        body = body.replace(
            'href="/phase2/voxel/">[[navigation.protocol]]',
            f'href="/phase2/{rules}/">[[navigation.protocol]]',
        )
        body = body.replace("Camera views, interactions and phone tests", "Camera position and phone tests")
    return body


# Homepage
ORDER = ("e03", "l01", "v01", "e04", "v02", "l02", "e05", "l03", "v03")
SHORT = {"e": "Evolving World", "l": "Lighthouse", "v": "Fishing Village"}


def gather(slots):
    phase = PHASE
    pairs = {}
    for slot in slots:
        assert slot in ORDER
        turns = []
        for i in range(1, 11 if slot[0] == "e" else 2):
            dirs = [phase / "results" / slot / f"{i:02d}" / a for a in ARM]
            if not all((folder / "result.json").exists() for folder in dirs):
                break
            rows = [record(folder / "result.json") for folder in dirs]
            assert all(
                r["turn"] == i
                and r["slot"] == slot
                and r["protocol"] == digest(PHASE / "registration-voxel/protocol.json")
                for r in rows
            )
            turns.append(rows)
        assert len(turns) > 0
        pairs[slot] = turns
    return pairs


def compact(rows):
    def arm_totals(index):
        side = [pair[index] for pair in rows]
        r = side[-1]
        c = r["review"]["counts"]
        by_turn = [dict(turn=u["turn"], **u["review"]["counts"]) for u in side]
        return dict(
            title=r["title"],
            kind=r["kind"],
            medium=r["review"]["requirements"]["medium"]["outcome"],
            touch=r["review"]["requirements"]["touch"]["outcome"],
            complete=c["applicable"] == c["verified"] and (r["task"] != "evolving" or len(rows) == 10),
            initial_complete=side[0]["review"]["counts"]["verified"]
            == side[0]["review"]["counts"]["applicable"],
            final_counts=c,
            nonpasses={
                name: item["outcome"]
                for name, item in r["review"]["requirements"].items()
                if item["outcome"] != "verified"
            },
            measurements=by_turn,
            regressions=sum(v["changes"].get("regression", 0) for v in by_turn),
            gaps=sum(v["changes"].get("verification gap", 0) for v in by_turn),
            agent_s=round(sum(u["session"]["duration"] for u in side), 3),
            agent_s_lower_bound=any(u.get("interruption") for u in side),
            requests=len(side),
            tool_actions=sum(u["session"]["actions"] for u in side),
            tool_failures=sum(u["session"]["tool_failures"] for u in side),
            play=r.get("play"),
            record=shots(r) + "/result.json",
        )

    return dict(
        slot=rows[0][0]["slot"],
        task=rows[0][0]["task"],
        saved=len(rows),
        sequence_complete=len(rows) == (10 if rows[0][0]["task"] == "evolving" else 1),
        path="/phase2/results/" + rows[0][0]["slot"] + "/",
        vm=arm_totals(0),
        three=arm_totals(1),
    )


def overview(pairs):
    original = record(HERE / "study.json")
    original.update(
        published_scored_creations=len(pairs) * 2,
        submitted_requests=sum(len(turns) * 2 for turns in pairs.values()),
        planned_requests=72,
        pairs=[compact(rows) for rows in pairs.values()],
        selection="First registered pair per task, including failures. Show the final submitted states by default on the homepage. Older experiments are separate.",
        endpoint="Verified non-preference checks divided by applicable non-preference checks. Each creator counts once at the last request. The initial result, touch requirement, unverified checks and preference are available separately.",
    )
    return original


# PURPOSE: show one creator's verified checks with unit and denominator.
def side(row):
    c = row["final_counts"]
    return f"<b>{c['verified']} of {c['applicable']} checks</b><span>{recorded(row['agent_s'], row.get('agent_s_lower_bound'))}</span>"


# PURPOSE: render the homepage table of all scored comparison pairs.
def table(data):
    lines = []
    for item in data["pairs"]:
        slot = item["slot"]
        progress = f" · {item['saved']} of 10 requests" if slot.startswith("e") and item["saved"] < 10 else ""
        lines.append(
            f'''<tr><th scope="row"><a href="{item["path"]}">{SHORT[slot[0]]} <span>{slot.upper()}{progress} · {benchmarks["label"](benchmarks["API"]["read"](PHASE / "indexed/lock.json")["comparisons"].get(slot, "original-03"))}</span></a></th><td>{side(item["vm"])}</td><td>{side(item["three"])}</td></tr>'''
        )
    return f"""<section id="all-pairs" class="block split comparisons">
 <div><p class="label">[[home.table_label]]</p><h2>[[home.table_title]]</h2>
 <p>[[home.table_intro]]</p>
 <p>[[home.table_note]]</p>
 <div class="links"><a href="/phase2/overview.json">[[home.download]]</a><a href="/phase2/tasks/">[[home.prompts]]</a><a href="/phase2/voxel/">Protocol</a></div></div>
 <div><table><thead><tr><th scope="col">Task and setup</th><th scope="col" title="[[home.table_legend]]">Virtual Matter</th><th scope="col" title="[[home.table_legend]]">Three.js</th></tr></thead><tbody>{"".join(lines)}</tbody></table>
 <p class="sub">Independent visual votes · pending</p></div></section>"""


def card(slot, rows):
    slug = "/phase2/results/" + slot + "/"
    i = len(rows)
    common = section(rows[-1], i, PHASE / "results" / slot)
    gallery = common.split(">", 1)[1]
    if '<button type="button" class="blind"' in gallery:
        gallery = gallery[
            : gallery.index("</button></div>", gallery.index('class="blind"')) + len("</button></div>")
        ]
    else:
        gallery = gallery.split('<p class="brief">')[0]
    name = SHORT[slot[0]]
    caption = f"{name} · {slot.upper()}"
    if slot[0] == "e":
        caption += " · Request " + str(i)
    gallery = re.sub("<h2>[^<]+</h2>", "<h2>" + caption + "</h2>", gallery, count=1)
    gallery = re.sub(r'<div class="signal">.*?</div>', "", gallery)
    if slot[0] == "e":
        text = "[[home.evolving]]"
        links = f'<a class="button" href="{slug}">[[home.inspect]] <span aria-hidden="true">→</span></a>'
        if i > 1:
            links += f'<a href="{slug}#retention">[[home.retention]]</a><a href="{slug}#stage-{i}">[[home.latest]]</a>'
    else:
        text = "[[home.lighthouse]]" if slot[0] == "l" else "[[home.village]]"
        links = f'<a class="button" href="{slug}">Compare the builds <span aria-hidden="true">→</span></a>'
    if not all(r.get("play") for r in rows[-1]):
        text += " At least one public player is unavailable. See the saved evidence for details."
    return f"""<section class="spotlight" data-stage id="example-{slot}">{gallery}<div class="row trial-end"><p>{text}</p><div class="links">{links}</div></div></section>"""


REFERENCE = {
    "calibration": "/phase2/calibration/vm/overview.jpg",
    "voxel": "/phase2/calibration/vm/overview.jpg",
    "tasks": "/phase2/calibration/vm/overview.jpg",
    "mobile": "/phase2/calibration/vm/overview.jpg",
    "protocol": "/phase2/calibration/vm/overview.jpg",
}


def latest_town(pairs):
    """Point to the latest reviewed town pair, including its feature view when available."""
    candidates = [rows[-1] for slot, rows in pairs.items() if slot.startswith("e") and rows]
    duo = max(candidates, key=lambda pair: max(r["session"]["ended"] for r in pair))
    slot, turn = duo[0]["slot"], duo[0]["turn"]
    path = f"/phase2/results/{slot}/#stage-{turn}"
    names = feature_views(duo[0])
    # Choose a scene only if both worlds supplied it for this request.
    key = next(
        (
            name
            for name in (
                "together",
                "district",
                "partner",
                "night",
                "people",
                "bridges",
                "tunnels",
                "train",
                "station",
            )
            if name in names
        ),
        None,
    )
    if key and all(
        feature_asset(r, key) in r["review"]["evidence_digest"]
        and has_image(PHASE / "results" / slot / f"{turn:02d}" / r["kind"], feature_asset(r, key))
        for r in duo
    ):
        path += "-" + key
    label = words.html("home.latest_town", slot=slot.upper(), feature=STEPS[turn - 1])
    return f'<a href="{e(path)}" data-latest-town>{label}</a>'


# PURPOSE: render the homepage in the GUIDELINES.md order: WHY IT EXISTS,
# 3D asset showcase, individual benchmarks, rankings, then recorded results.
def homepage(pairs, data, progress):
    first = data["pairs"][0]
    vm = first["vm"]["final_counts"]
    web = first["three"]["final_counts"]
    validate(first["slot"] == "e03" and vm["applicable"] == web["applicable"], "Check E03 scope")
    text = words.html("findings.summary", vm=vm["verified"], three=web["verified"], total=vm["applicable"])
    meta = [
        "Model · GPT-6.3 Astra",
        "Harness · Codex CLI 0.178.0",
        "Context cap · unrecorded",
        '<a href="/phase2/benchmarks/iterated-scene/#progress">'
        + words.html(
            "home.pair_count", count=progress["published_requests"], total=progress["planned_requests"]
        )
        + "</a>",
        words.html(
            "home.world_count", count=progress["at_final_request"], total=progress["planned_creations"]
        ),
        "[[home.devices]]",
        latest_town(pairs),
        '<a href="#all-pairs">[[home.all_scores]]</a>',
        '<a href="/phase2/benchmarks/iterated-scene/">Filter trials and view charts</a>',
    ]
    # PURPOSE: the homepage opens with WHY the site exists, then the 3D asset
    # showcase, then the individual benchmarks and the ranking entry. This order
    # follows website/GUIDELINES.md section 3.2.
    intro_block = intro(
        "[[home.why_eyebrow]]",
        "[[home.title]]",
        "[[home.why_exists]]",
        [
            "[[home.devices]]",
            '<a href="#showcase">[[home.showcase_title]]</a>',
            '<a href="#benchmarks">[[home.benchmarks_title]]</a>',
            '<a href="/phase2/rankings/">[[home.ranking_title]]</a>',
        ],
    )
    benchmark_links = "".join(
        f'<li><a href="{benchmarks["family_url"](key)}">[[families.{key}_name]]</a></li>'
        for key in benchmarks["API"]["FAMILIES"]
    )
    content = intro_block
    content += benchmarks["showcase_section"](6)
    content += (
        '<section class="block" id="benchmarks"><h2>[[home.benchmarks_title]]</h2>'
        '<p class="sub">[[home.benchmarks_intro]]</p>'
        f'<ul class="benchmark-links">{benchmark_links}</ul></section>'
    )
    content += (
        '<section class="block" id="rankings"><h2>[[home.ranking_title]]</h2>'
        '<p class="sub">[[home.ranking_intro]]</p>'
        '<p><a href="/phase2/rankings/">[[home.ranking_all]]</a></p></section>'
    )
    # PURPOSE: evidence closes the homepage flow: findings first, then the
    # recorded world cards and comparison table.
    content += (
        '<section class="block" id="findings"><h2>[[home.evidence_title]]</h2>'
        '<p class="sub">[[home.evidence_intro]]</p>'
        f'<p>{text}</p>'
        '<div class="meta">' + "".join("<span>" + x + "</span>" for x in meta) + "</div></section>"
    )
    pilot = benchmarks["API"]["read"](PHASE / "family-trials.json")
    pilot = [r for r in pilot if r["condition_id"] == "objects-01"]
    if pilot:
        copies = [benchmarks["API"]["read"](PROJECT / r["record"][1:]) for r in pilot]
        attempts = [h for trial in copies for h in trial["history"]]
        pilot_text = words.html(
            "home.pilot",
            trials=len(pilot),
            loaded=sum(h["valid"] for h in attempts),
            attempts=len(attempts),
        )
        content += f'<aside class="call"><p class="label"><a href="/phase2/benchmarks/small-object-benchmark/">Controlled object trials</a></p><p>{pilot_text}</p></aside>'
    sample = "".join(card(slot, pairs[slot]) for slot in ORDER[:3] if slot in pairs)
    content += (
        '<div id="experiments">' + sample + '<p class="sub">[[home.selection]]</p></div>' + table(data)
    )
    content += '<details class="earlier-research"><summary>Calibration, earlier towns and the research archive</summary><div class="block" id="calibration"><p class="label">[[home.calibration_label]]</p><p>[[home.calibration_intro]]</p></div>'
    content += read(HERE / "templates/home-history.html") + "</details>"
    first_vm = pairs["e03"][-1][0]
    cover = shots(first_vm) + "/overview.jpg"
    if not has_image(PHASE / "results" / "e03" / f"{len(pairs['e03']):02d}" / "vm", "overview.jpg"):
        cover = "/phase2/calibration/vm/overview.jpg"
    doc = page("/", "[[home.browser_title]]", "[[home.description]]", content, cover)
    return doc.replace("</head>", '<link rel="stylesheet" href="/phase2/timeline.css"></head>')


def preference(slot, info):
    path = f"/phase2/review/{slot}/"
    fragment = read(HERE / "templates/preference.html")
    body = fragment.replace("@@photos@@", e(json.dumps(info, separators=(",", ":")))).replace(
        "@@pair@@", f"/phase2/results/{slot}/"
    )
    doc = page(
        path,
        "Compare two revisions",
        "Use two views of each town to assess visual quality and atmosphere.",
        body,
    )
    return doc.replace(
        "</head>",
        '<link rel="stylesheet" href="/phase2/preference.css"><script defer src="/phase2/preference.js"></script></head>',
    )


def render():
    """Render the exact page files from the paired evidence in this checkout."""
    if not __debug__:
        raise RuntimeError("Run without -O so all consistency checks are active")
    words.used.clear()
    directory = PHASE / "results"
    present = {p.name for p in directory.iterdir() if p.is_dir() and not p.name.startswith(".")}
    validate("e03" in present and present <= {"e01", "e02", *ORDER}, "Unrecognized registration")
    pairs = gather([slot for slot in ORDER if slot in present])
    data = overview(pairs)
    yield "phase2/overview.json", (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode()
    family_pages, report = benchmarks["render"](words, page)
    progress = json.loads(report)["scene_progress"]
    validate(
        progress["published_requests"] == data["submitted_requests"]
        and progress["started_creations"] == data["published_scored_creations"]
        and progress["at_final_request"] == 2 * sum(item["sequence_complete"] for item in data["pairs"]),
        "Request counts disagree",
    )
    contents = {"index.html": homepage(pairs, data, progress)}
    contents.update(family_pages)
    yield "phase2/benchmarks/data.json", report
    yield from benchmarks["object_files"]()
    for asset in ("filters.js", "families.css"):
        yield "phase2/benchmarks/" + asset, (HERE / "static" / asset).read_bytes()
    yield "phase2/showcase.js", (HERE / "static" / "showcase.js").read_bytes()
    yield "phase2/supersample.js", (HERE / "static" / "supersample.js").read_bytes()
    for slug, cover in REFERENCE.items():
        path = f"/phase2/{slug}/"
        content = read(HERE / f"templates/{slug}.html")
        if slug in ("voxel", "mobile", "protocol"):
            explanation = '<p class="sub">In the original protocol below, a pair means two independent builds of the same brief, one per environment.</p>'
            if slug == "voxel":
                explanation += f'<p class="sub"><a href="{GH}/indexed">Documentation extension</a> · V02, L02, E05, L03 and V03 have separately identified creator tools.</p>'
            content = content.replace("</section>", explanation + "</section>", 1)
        contents[f"phase2/{slug}/index.html"] = page(
            path, f"[[{slug}.browser_title]]", f"[[{slug}.description]]", content, cover
        )
    for slot in sorted(present):
        contents[f"phase2/results/{slot}/index.html"] = build_pair(slot, directory)
    completed = [s for s, steps in pairs.items() if s.startswith("e") and len(steps) == 10]
    if completed:
        api = runpy.run_path(str(PHASE / "preferences.py"))
        for slot in completed:
            info = dict(
                slot=slot, registration=api["PHASE"], version=api["VERSION"], frames=api["material"](slot)
            )
            contents[f"phase2/review/{slot}/index.html"] = preference(slot, info)
        for asset in ["preference.js", "preference.css"]:
            yield "phase2/" + asset, (HERE / "static" / asset).read_bytes()
    for name, value in contents.items():
        output = words.apply(value)
        validate(output.count('href="mailto:bench@atomontage.com"') == 1, name)
        validate("[[home." not in output and "[[comparison." not in output, name)
        yield name, output.encode()
    words.check()
    for name in ("study.css", "study.js", "timeline.css", "timeline.js"):
        yield "phase2/" + name, (HERE / "static" / name).read_bytes()
    yield "public-sans.woff2", (HERE / "static/public-sans.woff2").read_bytes()
    yield "jetbrains-mono.woff2", (HERE / "static/JetBrainsMono-Regular.woff2").read_bytes()
    yield "jetbrains-mono-bold.woff2", (HERE / "static/JetBrainsMono-Bold.woff2").read_bytes()
    yield "mark.svg", (PROJECT / "matterbench/web/mark.svg").read_bytes()
