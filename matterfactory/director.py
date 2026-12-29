"""Translate the owner's choices into the next commission. Reviews remain private."""

from collections import Counter
import copy
from math import sqrt
from random import Random

from .design import check, digest, encode, need, number, one_of, SOUNDS, TRANSLATIONS
from .editions import FAMILIES, PALETTES

MODES = {
    "roadster": "ride",
    "timebird": "toggle",
    "coffer": "latch",
    "pump": "spring",
    "fan": "toggle",
    "orrery": "toggle",
    "toaster": "spring",
    "hare": "toggle",
    "carousel": "index",
    "beacon": "latch",
    "postbox": "index",
    "bookcart": "ride",
    "tidal": "index",
    "nightwatch": "index",
}

TASKS = {
    "nightwatch": (
        "a gimballed observatory that launches a probe when you survey three stars. Use the sight option",
        "a harbour telescope spotting three coloured beacons to raise a lighthouse lantern. Use the sight option",
        "a captain’s brass sight for finding three planets and unfolding an engraved sky chart. Use the sight option",
    ),
    "tidal": (
        "a seaside prize crane that catches a toy by its lifting stud and sets it on a padded tray. Use the three-dial sorter option",
        "a working claw machine that delivers a starfish through three timed motions after a three-dial solve. Use the sorter option",
        "a boardwalk ropeway with a prize basket that crosses the harbour after all three wheels point up. Use the sorter option",
    ),
    "bookcart": (
        "a three-wheeled pushcart that opens a circulating library while parked. Follow the cart contract for the rear push bar and steerable fork",
        "a three-wheeled handcart with a hinged cabinet for a clock mender, operated with the cart option",
        "a pushable three-wheeled street theatre with a rising stage. Use the cart option",
    ),
    "postbox": (
        "a three-dial postal puzzle with notched cams and a winged courier that rises from a split roof",
        "a three-dial route puzzle where a tiny funicular comes out of a tunnel when all arrows point up",
        "an articulated blossom in a match-three sorting case operated by three independent wheel controls",
    ),
    "beacon": (
        "a coastguard signal case whose cross bolt releases the shutters before a beacon rises and two arms unfold",
        "a collapsible survey tower with a real nested mast that extends after the roof clears",
        "a traveling field microscope that unfolds its carrying case before raising a specimen stage and eyepiece",
    ),
    "carousel": (
        "a four-position lunch counter with a geared serving carousel and four different plated dishes",
        "a four-position mechanical theatre that turns the page to reveal a different miniature exhibit",
        "a rotating cabinet that brings four different tools to the front, each on a fitted cradle",
    ),
    "hare": (
        "a running wooden hare with kicking legs, flicking ears and a visible crank-driven lifting yoke",
        "a galloping wooden foal with a bobbing head above a visible train of gears",
        "a mechanical leaping salmon, its articulated tail following the cam driving its body",
    ),
    "toaster": (
        "a two-slot pop-up toaster with real cutaway bread, moving carriage and timer dial",
        "a countertop waffle iron that opens on a hinge to reveal its gridded plates and a baked waffle",
        "a spring-loaded espresso lever machine with a gasket, group head, water tank and steam arm",
    ),
    "roadster": (
        "a short-wheelbase courier bicycle whose bell, brakes and pedals read at a glance",
        "a rideable freight trike with an open basket and a visible steering linkage",
        "a pedal-powered boardwalk runabout with a horn and a surprising luggage rack",
    ),
    "timebird": (
        "a mechanical kingfisher that sings and moves the hand of a tiny clock",
        "a wind-up shore crab with an articulated display and a surprising call",
        "a clockwork insect that unfolds its wing cases to reveal the mechanism",
    ),
    "coffer": (
        "a traveller's compass case with a hinged lid and an instrument inside that moves on opening",
        "a folding cartographer's desk with a hidden device that turns as it opens",
        "a harbour pilot's cabinet that unfolds to show a working instrument",
    ),
    "pump": (
        "a spring-return floor pump with an air bleed and a pressure gauge",
        "a bring-your-own ink printing press with a spring lever, platen and relief block",
        "a hold-to-operate telegraph key with a linked mechanical semaphore",
    ),
    "fan": (
        "a switchable openwork desk fan with curved blades and a physical switch",
        "a paddle mill model with a rocker, crank and rotating wheel",
        "a dockyard ventilator with visible moving vanes, feet and a safety cage",
    ),
    "orrery": (
        "a working table orrery with different orbital speeds and a ringed planet",
        "a wind-up deep-sea diving diorama in which creatures orbit the bell",
        "a tabletop kinetic sculpture with a counterweight and several tempos",
    ),
}
PLACES = (
    "for a high mountain post office",
    "for an archipelago ferry",
    "for a polar expedition",
    "for a desert observatory",
    "for a harbour night market",
    "for the keeper of a fog signal",
    "for an early electric tram depot",
    "for the greenhouse of a botanical institute",
)
MATERIALS = (
    "signal enamel, calf leather and machined brass",
    "dark timber, cast iron and sea green",
    "weathered copper with an ivory detail",
    "painted steel and marigold rubber",
    "indigo ceramic, pale timber and warm metal",
)
DETAILS = (
    "Give the mechanism a single beautiful pair of contrasting pivots.",
    "Leave enough open space to understand the transmission from the back.",
    "Put a tiny tool, indicator or handle precisely where a hand would need it.",
    "Build a maker's mark out of a few solid shapes, with no text.",
    "Use repeated ribs of varying lengths to guide the eye toward the action.",
    "Let a small contrasting pointer make the state change visible.",
    "Balance the profile around an actual load-bearing foot or axle.",
)


def choose_family(history, feedback=()):
    """Weighted fair rotation with an explicit floor for exploration."""
    counts = Counter()
    recent = {}
    likes = Counter()
    passes = Counter()
    for i, r in enumerate(history):
        family = r["family"]
        if family not in FAMILIES:
            continue
        counts[family] += 1
        recent[family] = i
        if r["review"] == "keep":
            likes[family] += 1
        if r["review"] == "pass":
            passes[family] += 1
    comparable = dict(MODES, bookcart="cart", postbox="sorter", tidal="sorter", nightwatch="sight")
    for r in feedback:
        if r["decision"] not in ("keep", "pass"):
            continue
        # A reviewed import or one-off brief has no reliable workshop family.
        # Split one vote over comparable interactions instead of guessing its subject.
        family = r["family"]
        options = (
            [family] if family in FAMILIES else [f for f, mode in comparable.items() if mode == r["mode"]]
        )
        votes = likes if r["decision"] == "keep" else passes
        for f in options:
            votes[f] += 1 / len(options)

    def score(f):
        weight = (1 + min(2, sqrt(likes[f]))) / (1 + min(2, sqrt(passes[f])))
        return counts[f] / weight, -weight, recent.get(f, -1)

    pool = list(FAMILIES)
    if history and history[-1]["family"] in pool:
        pool.remove(history[-1]["family"])
    return min(pool, key=score)


def commission(family, edition, author):
    """Auto briefs vary the actual mechanism, audience and art direction for a hosted creator."""
    jobs = TASKS[family]
    if author == "workshop":
        return f"Construct {jobs[0]} as workshop edition {edition + 1}. Use the matching parametric plan."
    rng = Random(f"commission/{family}/{edition}")
    subject = jobs[edition % len(jobs)]
    if edition >= len(jobs) and edition % 2:
        subject = (
            "an original "
            + {
                "timebird": "clockwork animal",
                "coffer": "fold-out instrument",
                "pump": "spring-return hand tool",
                "roadster": "pedal vehicle",
                "fan": "rotary machine",
                "orrery": "desktop kinetic sculpture",
                "toaster": "small cutaway kitchen appliance",
                "hare": "articulated wooden animal with an eccentric and a sliding yoke",
                "carousel": "four-position selector with a quarter-turn mechanism",
                "beacon": "folding instrument with a latch and sequential moving joints",
                "postbox": "three-wheel sorting puzzle with a physical moving prize",
                "nightwatch": "two-axis sighting game with a moving reward after all three targets",
                "tidal": "three-dial sorter puzzle with linked joints that deliver a prize",
                "bookcart": "three-wheel handcart with the cart option and a parked display",
            }[family]
            + " with a mechanism of your own design"
        )
    return (
        f"Design {subject} {rng.choice(PLACES)}. Build the palette around {rng.choice(MATERIALS)}. "
        f"{rng.choice(DETAILS)} Give it a name, make it operable immediately and consider the view from behind."
    )


def validate_tuning(tuning):
    need(type(tuning) is dict and set(tuning) <= {"rate", "palette", "cue"}, "Invalid edition options")
    if "rate" in tuning:
        number(tuning["rate"], 0.1, 10, "Rate")
    if "palette" in tuning:
        one_of(tuning["palette"], {p[0] for p in PALETTES}, "palette")
    if "cue" in tuning:
        one_of(tuning["cue"], SOUNDS, "cue")
    return tuning


def tune(parent, options):
    """Structured art direction is also available on editions made without a model."""
    d = copy.deepcopy(check(parent))
    validate_tuning(options)
    for k in ("rate", "cue"):
        if k in options:
            d[k] = options[k]
    if d["cue"] != parent["cue"] and not {"cart", "sorter", "alignment", "sight"}.intersection(d):
        # A cue change is independent of the model's geometry.
        d["story"] = {
            "ride": "Mount, steer and coast. Brake to a stop before stepping off.",
            "toggle": "Switch the mechanism on and off and watch it return to rest.",
            "spring": "Press and hold to move the mechanism. Release it to let it return.",
            "latch": "Open the mechanism, look inside and close it again.",
            "index": "Tap Next to step through four selections. Let the selector settle before each press.",
        }[d["mode"]] + f" Play the {d['cue']} with the sound control."
    if "palette" in options:
        _, enamel, deep, trim = next(p for p in PALETTES if p[0] == options["palette"])
        colors = {
            color: target
            for p in PALETTES
            for color, target in zip(p[1:], (enamel, deep, trim), strict=True)
        }
        # A coloured part keeps its actual substrate through the entire solid.
        surfaces = [b for p in d["parts"] for b in p["brushes"] if b[1] != "cut"]
        paints = [b for b in surfaces if b[1] == "paint" or b[2] in colors]
        if not paints:
            paints = [
                b for b in surfaces if b[1] in ("steel", "ceramic", "plastic", "aluminium", "fabric")
            ] or surfaces
        if not any(b[2] in colors for b in paints):
            for (color, _), target in zip(
                Counter(b[2] for b in paints).most_common(3), (enamel, deep, trim)
            ):
                colors[color] = target
        for b in paints:
            b[2] = colors.get(b[2], b[2])
        prefix, sep, rest = d["name"].partition(" ")
        if prefix in {p[0] for p in PALETTES} and sep:
            d["name"] = (options["palette"] + " " + rest)[:54]
    if options:
        need(d != parent, "Those settings already match the original. Choose a different change.")
    return check(d)


def workshop(family, edition):
    """Vary the mould, then graduate the scale. Never rescale a rider out of its seat."""
    d = FAMILIES[family](edition)
    if edition < 6:
        return d
    rng = Random(f"dimensions/{family}/{edition}")
    if d["mode"] == "ride":
        # Move the bearing, fork, rider controls and wheel together.
        d = FAMILIES[family](edition, reach=rng.uniform(-0.041, 0.055))
    else:
        factor = rng.uniform(1.005, 1.10)
        for p in d["parts"]:
            p["pivot"] = [round(x * factor, 5) for x in p["pivot"]]
            if p["drive"][0] in TRANSLATIONS:
                p["drive"][2] = round(p["drive"][2] * factor, 5)
            for b in p["brushes"]:
                b[3:] = [round(v * factor, 5) for v in b[3:]]
    return check(d)


def fingerprint(design):
    """Titles and descriptions cannot disguise a repeated recipe."""
    return digest(encode({k: v for k, v in check(design).items() if k not in ("name", "story")}))
