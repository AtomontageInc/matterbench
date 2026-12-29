"""Private, model-free fort pilot. No Studio or network."""

import json
import shutil
import subprocess

import pytest

from matterfactory import outpost, rider
from matterfactory.design import HERE, Invalid, check, digest, encode, summary
from matterfactory.fit import anchors, substrate


def key(d):
    return digest(encode(d))


def yard():
    gate, jeep, tank = outpost.gatehouse(), outpost.trail_jeep(), outpost.scout_tank()
    return gate, jeep, tank, outpost.course([key(d) for d in (gate, jeep, tank)])


@pytest.mark.parametrize("build", [outpost.trail_jeep, outpost.scout_tank])
def test_driver_has_steering_and_level_fixed_pads(build):
    d = check(build())
    fit = anchors(d)
    assert fit["hands"]["id"] == "steering"
    feet = fit["feet"]
    body = next(p for p in d["parts"] if p["id"] == feet["id"])
    assert body["drive"][0] == "fixed"
    for side, sign in (("l", -1), ("r", 1)):
        pad = feet[side]
        assert pad["body"] == {"id": body["id"], "pivot": body["pivot"]}
        x, y, z = pad["at"]
        assert sign * z > 0
        top = y + pad["support"][1]
        assert substrate(body, (x, top - 0.002, z)) == "rubber"
        assert not substrate(body, (x, top + 0.002, z))


@pytest.mark.skipif(not shutil.which("lua"), reason="Lua not installed")
@pytest.mark.parametrize("build", [outpost.trail_jeep, outpost.scout_tank])
def test_driver_lua_rig(build):
    result, samples = rider.simulate(build())
    assert result["passed"] and result["frames"] == 433
    assert "fixed pads" in result["method"]
    assert len(samples) == 2


@pytest.mark.parametrize(
    "pads, message",
    [
        (None, "Expected footrests"),
        (["body", 1], "Expected footrests"),
        (["missing", 14, 17], "fixed part"),
        (["steering", 1, 2], "fixed part"),
        (["body", 0, 17], "reference"),
        (["body", 14, 999], "reference"),
        (["body", 14.0, 17], "reference"),
        (["body", True, 17], "reference"),
        (["body", 14, 14], "size and side"),
        (["body", 17, 14], "size and side"),
    ],
)
def test_pad_references_are_validated(pads, message):
    with pytest.raises(Invalid, match=message):
        check(dict(outpost.trail_jeep(), footrests=pads))


def test_feet_require_a_steerable_ride():
    with pytest.raises(Invalid, match="steerable ride"):
        check(dict(outpost.gatehouse(), footrests=["bastions", 1, 2]))
    d = outpost.trail_jeep()
    d["parts"] = [p for p in d["parts"] if p["drive"][0] != "steer"]
    with pytest.raises(Invalid, match="steerable ride"):
        check(d)


@pytest.mark.parametrize("defect", ["removed", "blocked", "cut", "too far"])
def test_padding_is_inspected_after_all_brushes(defect):
    d = outpost.trail_jeep()
    brushes = d["parts"][0]["brushes"]
    left = brushes[d["footrests"][1] - 1]
    x, y, z = left[3:6]
    message = "exposed supporting surface"
    if defect == "removed":
        brushes.append(["box", "cut", "000000", x, y, z, 0.14, 0.08, 0.08])
    elif defect == "blocked":
        brushes.append(["box", "steel", "554433", x, y + 0.035, z, 0.14, 0.04, 0.08])
    elif defect == "cut":
        left[1:3] = ["cut", "000000"]
        message = "solid box"
    else:
        left[3] = 1.6
        message = "out of reach"
    with pytest.raises(Invalid, match=message):
        check(d)


def test_tower_has_floor_ladder_hollow_and_slit():
    gate = check(outpost.gatehouse())
    parts = {p["id"]: p for p in gate["parts"]}
    wall = parts["bastions"]
    assert parts["bolt"]["parent"] == "west"
    for name in ("west", "east"):
        assert parts["bolt"]["window"][1] < parts[name]["window"][0]
    for sign in (-1, 1):
        x = sign * 1.912 / 2
        assert substrate(wall, (x, 0.907 / 2, 0.123 / 2)) == "wood"
        assert substrate(wall, (x, 0.306 / 2, -0.246 / 2)) == "wood"
        assert not substrate(wall, (x, 0.76, 0))
        for side in (-1, 1):
            z = 0.476 * side / 2
            assert not substrate(wall, (x, 1.61 / 2, z))
            assert substrate(wall, (x + 0.155, 1.61 / 2, z)) == "brick"


def test_course_limits_are_for_the_measured_designs_only():
    gate, jeep, tank, course = yard()
    assert course["gate"] == key(gate)
    for d in (jeep, tank):
        lo, hi = summary(d)["bounds"]
        back, front, width = course["rides"][key(d)]
        assert back >= -lo[0] and front >= hi[0] and width >= max(abs(lo[2]), hi[2])
    for keys in ([key(gate)], [key(gate), key(jeep), key(tank), "another"], [key(gate), key(jeep), "old"]):
        with pytest.raises(Invalid, match="Select"):
            outpost.course(keys)


@pytest.mark.skipif(not shutil.which("node"), reason="Node not installed")
def test_start_drive_through_reverse_and_reset():
    gate, jeep, tank, course = yard()
    cases = [
        dict(gate=dict(gate, extent=course["rides"][key(d)]), vehicle=dict(d, fit=anchors(d)))
        for d in (jeep, tank)
    ]
    js = """
    const assert=require('node:assert/strict');
    const ride=require('./ride.js'),fort=require('./fort.js');
    for(const {gate,vehicle:d} of JSON.parse(require('node:fs').readFileSync(0,'utf8'))){
      const course=fort.make(gate),s=ride.start(),poses=new Map();
      assert.equal(course.elevation([0,.88,0],0,.17,12),.17);
      assert(course.elevation([10,.88,0],.30,.17,12)>.6);
      assert.equal(course.elevation([10,.88,0],0,.17,12),.17);
      const step=(f,n)=>{for(let k=0;k<n;k++)course.step(d,s,1/60,f,0,0,false)};
      const reset=()=>{ride.button(d,s,'reset');course.reset(s)};
      course.pose(poses);
      const west=poses.get('#west'),bolt=poses.get('#bolt');
      assert.equal(course.caption(s),'Ride to open');
      assert(ride.button(d,s,'use'));
      step(0,22);course.pose(poses);
      assert.equal(course.caption(s),'Unlocking');
      assert.deepEqual(poses.get('#west'),west);
      assert.notDeepEqual(poses.get('#bolt').pos,bolt.pos);
      step(1,81);
      assert.equal(course.caption(s),'Opening');
      assert(s.x<5.6&&!s.through);
      step(1,241);course.pose(poses);
      assert.notDeepEqual(poses.get('#west').turn,west.turn);
      assert.equal(course.caption(s),'Through the gate');
      assert(s.x>8.3);
      const x=s.x;
      step(-1,75);
      assert(s.x<x);
      reset();course.pose(poses);
      assert(!s.through&&!s.entered&&!s.mounted);
      assert.deepEqual(poses.get('#west'),west);
      assert.deepEqual(poses.get('#bolt'),bolt);
      assert(ride.button(d,s,'use'));
      s.z=1.6;step(1,360);
      assert(s.x<5.6&&!s.through);
      reset();assert(ride.button(d,s,'use'));
      s.z=5;step(1,260);
      assert(s.x>9&&!s.through);
      s.x=7.6;s.z=0;step(1,90);
      assert(!s.through);
    }
    """
    subprocess.run(
        ["node", "-e", js], input=json.dumps(cases), text=True, cwd=HERE / "web", check=True, timeout=12
    )
