"""Reproduce the coordinate study from its checksummed archives, without running a model."""

from matterbench import axes
from matterbench.followups import rebuild

if __name__ == "__main__":
    report = rebuild(axes, __doc__)
    for task, result in report["tasks"].items():
        print(task, result["joint"], result["difference_pp"], "percentage points")
