import runpy
from matterbench.core import digest


def test_design_targets_every_automated_check_and_no_unchanged_mutants():
    suite = runpy.run_path("scripts/probe_controls.py")
    references, faults, sites, hashes = set(), set(), set(), set()
    for task, key, _, kind, targets in suite["definitions"]():
        assert (task, key) not in sites
        sites.add((task, key))
        if kind == "reference":
            references.update((task, target) for target in targets)
        if kind == "fault":
            faults.update((task, target) for target in targets)
        _, w = suite["scene"](task, key)
        assert digest(w) not in hashes
        hashes.add(digest(w))
    assert references == faults
    assert len(references) == 26
    assert len(sites) == 39
