"""Handcart contract and dimensions for the replaceable walking operator."""

from .design import need, number
from .fit import substrate


def grips(d):
    need(
        d["mode"] == "ride" and "alignment" not in d and "sorter" not in d,
        "A pushcart requires a wheeled chassis",
    )
    number(d["rate"], 0.6, 2.4, "maximum walking speed")
    x, y, z = d["seat"]
    need(
        -1.48 <= x <= -0.82 and y == 0.852 and z == 0,
        "Set the standing hip behind the axle on the centre line",
    )
    parts = d["parts"]
    case = parts[0]
    index = d["cart"]
    need(
        case["drive"][0] == "fixed" and type(index) is int and 1 <= index <= len(case["brushes"]),
        "Point to the handbar in the first fixed part",
    )
    bar = case["brushes"][index - 1]
    need(
        bar[0] in ("rod", "bar")
        and bar[1] != "cut"
        and bar[3:5] == bar[6:8]
        and min(bar[5], bar[8]) <= -0.27
        and max(bar[5], bar[8]) >= 0.27
        and 0.019 <= bar[9] <= 0.049,
        "Make a horizontal solid push bar at least 54 cm across",
    )
    u, v = bar[3:5]
    need(
        0.37 <= u - x <= 0.506 and 0.94 <= v <= 1.125, "Keep both grips within the walking operator's reach"
    )
    need(all(substrate(case, [u, v, i * 0.001]) for i in range(-246, 247, 6)), "A cut breaks the push bar")
    need(
        all(p["drive"][0] in ("roll", "steer", "swing", "slide", "fixed") for p in parts)
        and any(p["drive"][0] in ("swing", "slide") for p in parts),
        "Use wheels, a fork and a mechanism that can open while parked",
    )
    back = [p for p in parts if p["drive"][0] == "roll" and p["pivot"][0] == 0]
    front = [p for p in parts if p["drive"][0] == "roll" and p["pivot"][0] > 0]
    need(
        len(front) == 1 and len(back) == 2 and len([p for p in parts if p["drive"][0] == "roll"]) == 3,
        "Use two rear wheels and one front wheel on the centre line",
    )
    base, _, side = front[0]["pivot"]
    need(
        0.38 <= base <= 1.36
        and side == 0
        and abs(back[0]["pivot"][2]) >= 0.204
        and back[0]["pivot"][2] == -back[1]["pivot"][2]
        and back[0]["drive"][2] == back[1]["drive"][2],
        "Centre the fork and match the rear wheel spacing and radii",
    )
    need(
        all("parent" not in p and abs(p["pivot"][1] - p["drive"][2]) < 0.001 for p in front + back),
        "Centre each wheel at its radius above the floor",
    )
    fork = [p for p in parts if p["drive"][0] == "steer"]
    need(
        len(fork) == 1
        and fork[0]["drive"][1:] == ["y", 24]
        and fork[0]["pivot"][0] == base
        and fork[0]["pivot"][2] == 0
        and "parent" not in fork[0],
        "Match the 24-degree fork to the front axle",
    )
    for p in parts:
        if p.get("parent"):
            need(
                p["drive"][0] in ("swing", "slide")
                and all(
                    parent["drive"][0] in ("swing", "slide")
                    for parent in parts
                    if parent["id"] == p["parent"]
                ),
                "Only the parked mechanism can have linked joints",
            )
    return dict(
        base=base, hands=dict(id=case["id"], pivot=case["pivot"], l=[u, v, -0.212], r=[u, v, 0.212])
    )
