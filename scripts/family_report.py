"""Reproduce the two-family study from its checksummed archives, without running a model."""

from matterbench import family
from matterbench.followups import rebuild

if __name__ == "__main__":
    report = rebuild(family, __doc__)
    for model, result in report["signal"].items():
        print(model, result["difference_pp"], "percentage points")
    print("SmolLM2 minus Qwen", report["change_difference_pp"], "percentage points")
