from itertools import product
import runpy

import pytest

recount = runpy.run_path("scripts/count_signal.py")


def examples(study):
    variant, models, seeds = recount["STUDIES"][study]
    for model, kit, seed, action in product(models, recount["KITS"], seeds, ("walk", "spin", "switch")):
        result = "pass"
        i = seed - seeds.start
        if action == "walk" and i in (0, 9):
            result = "unobserved"
        if kit == "edits" and action == "spin" and i in (1, 2):
            result = "fail"
        if kit == "assembly" and action == "switch" and i == 3:
            result = "fail"
        yield dict(
            variant=variant,
            model=model,
            workflow=kit,
            seed=str(seed),
            check=action,
            observation=result,
            guide=recount["KITS"][kit],
            kind="model",
            track="controlled",
            environment="threejs",
            turn="1",
            version="1.0.0",
            task="signal",
            run=f"{model}-{kit}-{seed}",
            recorded=str(result != "unobserved"),
            recorded_status=result if result != "unobserved" else "",
        )


@pytest.mark.parametrize("study", ["field", "family"])
def test_standalone_count_keeps_unobserved_and_separates_studies(study):
    rows = list(examples("field")) + list(examples("family"))
    rows.extend([dict(rows[0], track="practical"), dict(rows[1], task="village")])
    result = recount["count"](rows[::-1], study)
    assert set(result) == set(recount["STUDIES"][study][1])
    for m in result.values():
        assert m["edits"]["complete_auto"] == 6 and m["assembly"]["complete_auto"] == 7
        assert m["edits"]["criteria"]["walk"] == {"pass": 8, "unobserved": 2}
        assert m["both"] == 5 and m["edits_only"] == 1 and m["assembly_only"] == 2
        assert m["neither"] == 2 and m["difference_pp"] == 10


@pytest.mark.parametrize(
    "defect",
    ["one_missing", "allocation_missing", "duplicate", "seed", "reused_id", "split_id", "guide", "changed"],
)
def test_standalone_count_rejects_mismatches(defect):
    rows = list(examples("field"))
    if defect == "one_missing":
        rows.pop()
    elif defect == "allocation_missing":
        del rows[-3:]
    elif defect == "duplicate":
        rows.append(rows[1])
    elif defect == "seed":
        rows[0]["seed"] = "123"
    elif defect == "reused_id":
        for i in range(3):
            rows[i]["run"] = rows[-1]["run"]
    elif defect == "split_id":
        rows[1]["run"] = "different"
    elif defect == "guide":
        rows[0]["guide"] = "different"
    elif defect == "changed":
        rows[1]["recorded_status"] = "fail"
    with pytest.raises(ValueError):
        recount["count"](rows, "field")
