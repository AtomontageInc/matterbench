"""Compile the handcart extension without changing the controllers in earlier recipes."""

from .design import HERE, need, digest

FEATURES = HERE / "lua" / "features"


def revision(d):
    if "cart" not in d:
        return ""
    return digest((HERE / "cart.py").read_bytes()) + "".join(
        digest((FEATURES / name).read_bytes())
        for name in ("CartUse.lua", "CartPose.lua", "CartPlayer.lua", "CartHint.lua")
    )


def block(raw, start, stop, name):
    need(raw.count(start) == 1 and raw.count(stop) == 1, "Unexpected demo script")
    left, i = raw.index(start), raw.index(stop)
    need(left < i, "Invalid demo layout")
    return raw[:left] + (FEATURES / name).read_text() + "\n" + raw[i:]


def extend(name, raw):
    if name in ("MF Use.lua", "MF Motion.lua"):
        head, sep, end = raw.rpartition("return self")
        need(sep and not end.strip(), "Unrecognised controller ending")
        extra = "CartUse.lua" if name == "MF Use.lua" else "CartPose.lua"
        return head + (FEATURES / extra).read_text() + "\nreturn self\n"
    if name == "MF Player.lua":
        raw = block(raw, "function self:rider(s)", "function self:frame(s)", "CartPlayer.lua")
        raw = block(raw, '    local cue="@@CUE@@"', "    if self.caption~=text then", "CartHint.lua")
        return raw.replace('ride and "Ride" or "@@USE@@"', '"Push"').replace("@@CUE@@", "Display")
    if name == "MF Sound.lua":
        line = 'local rate=s.mode=="ride" and math.min(s.speed/5,1) or s.amount'
        need(raw.count(line) == 1, "Unexpected sound driver")
        return raw.replace(
            line, "local rate=s.amount>0 and s.amount<1 and .57 or math.min(math.abs(s.speed)/2.4,1)"
        )
    return raw


def validate(d, active):
    proof = active["cart"]
    trace = active["timeline"]
    moving = {p["id"] for p in d["parts"] if p["drive"][0] != "fixed"}
    need(
        active["mode"] == "ride"
        and active["mounted"]
        and active["travel"] > 0.1
        and trace["total"] == trace["frames"] == 334
        and trace["step"] == 0.02
        and set(trace["first"]) == moving
        and proof["moved"] == len(moving)
        and proof["forward"] > 0.3
        and proof["reverse"] > 0.03
        and abs(proof["turn"]) > 0.01
        and abs(proof["forward"] - proof["reverse"] - active["travel"]) < 0.00001
        and proof["served"] == 1
        and proof["blocked"] == 80
        and proof["sounds"] == 2
        and active["amount"] == 1
        and trace["closed"] == 0
        and 0 <= trace["maxFraction"] < 1e-6
        and 0 <= trace["maxDistance"] < 0.0001
        and 0 <= trace["maxAxis"] < 0.0001,
        "Incomplete rolling and parked cart measurements",
    )


def receipt(d, root, result):
    from .design import decode, encode

    path = root / "native" / "copy-movement.json"
    need(
        path.resolve() == path and path.is_file() and path.stat().st_size <= 500_000,
        "Missing native motion record",
    )
    record = decode(path.read_bytes(), limit=500_000)
    need(
        type(record) is dict
        and type(result) is dict
        and type(result.get("cart")) is dict
        and record.get("cart") == result["cart"]
        and record.get("timeline") == result.get("timeline"),
        "Cart exercise differs from the native receipt",
    )
    need(
        record.get("independent") and record.get("close") and not record.get("far") and record.get("cue"),
        "Missing cart range or isolation evidence",
    )
    validate(d, record)
    return dict(
        schema="matterfactory.cart/1",
        design_sha256=digest(encode(d)),
        exercise=record["cart"],
        timeline=record["timeline"],
    )
