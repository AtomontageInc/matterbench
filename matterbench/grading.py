"""Conservative evidence aggregation, separate from the renderer and agent."""

import math
import statistics
from collections import Counter

from .core import requirements, digest


def grade(task, n, observation, previous=None):
    checks = []
    for req in requirements(task, n):
        evidence = observation.get("probes", {}).get(req["probe"])
        checks.append(
            {
                **req,
                **(
                    evidence
                    or {
                        "status": "review",
                        "evidence": "No validated probe for this criterion and adapter.",
                    }
                ),
            }
        )
    count = Counter(x["status"] for x in checks)
    prior = {x["id"] for x in (previous or {}).get("checks", []) if x["status"] == "pass"}
    retained = [x["id"] for x in checks if x["id"] in prior and x["status"] == "pass"]
    lost = [x["id"] for x in checks if x["id"] in prior and x["status"] == "fail"]
    unknown = [x["id"] for x in checks if x["id"] in prior and x["status"] == "review"]
    execution = {
        k: observation.get(k) for k in ("build", "runtime", "render", "access", "connection", "publication")
    }
    if "compiler" in observation:
        execution.update(syntax=observation["syntax"], compiler=observation["compiler"])
    failure = observation.get("failure")
    if failure:
        status = failure
    elif not execution["build"]:
        status = "build_error"
    elif not execution["runtime"]:
        status = "runtime_error"
    elif not execution["render"]:
        status = "render_error"
    elif execution["connection"] is False:
        status = "connection_error"
    elif count["fail"]:
        status = "functional_failure"
    elif count["review"] or execution["connection"] is None:
        status = "needs_review"
    else:
        status = "success"
    new = checks[-len(task["turns"][n - 1]["requirements"]) :]
    return {
        "status": status,
        "execution": execution,
        "checks": checks,
        "passed": count["pass"],
        "total": len(checks),
        "failed": count["fail"],
        "review": count["review"],
        "errors": observation.get("errors", []),
        "latest": "fail"
        if any(r["status"] == "fail" for r in new)
        else "review"
        if any(r["status"] == "review" for r in new)
        else "pass",
        "preservation": {
            "previous_passes": len(prior),
            "retained": retained,
            "regressions": lost,
            "unverified": unknown,
            "retention": ratio(len(retained), len(prior)),
            "regression_rate": ratio(len(lost), len(prior) - len(unknown)),
        },
        "visual": None,
        "player_experience": None,
    }


def ratio(a, b):
    return round(a / b, 6) if b else None


def wilson(k, n):
    if not n:
        return None
    z = 1.959964
    center = (k + z * z / 2) / (n + z * z)
    d = z * math.sqrt(k * (1 - k / n) + z * z / 4) / (n + z * z)
    return [round(max(0, center - d), 4), round(min(1, center + d), 4)]


def summary(records):
    n = len(records)
    source_only = bool(n) and all(r.get("configuration", {}).get("vm_source_only") for r in records)
    winners = [r for r in records if r["status"] == "success"]
    costs = [r["metrics"]["inference_usd"] for r in records]
    cost = sum(costs) if all(c is not None for c in costs) else None
    total = sum(r["grade"]["total"] for r in records)
    passed = sum(r["grade"]["passed"] for r in records)
    duration = sum(r["metrics"]["wall_seconds"] for r in records)
    mods = [s for r in records for s in r["steps"][1:]]
    histories = [s["grade"]["preservation"] for s in mods]
    old = sum(h["previous_passes"] for h in histories)
    verified = old - sum(len(h["unverified"]) for h in histories)
    regressions = sum(len(h["regressions"]) for h in histories)
    costkind = sorted(set(r["metrics"]["cost_kind"] for r in records))
    if len(costkind) > 1:
        cost = None
    # A billed revision may end before a snapshot can commit. Include charges
    # after turn one even when the last modification never reached grading.
    edited = [r for r in records if r["steps"]]
    mod_cost = (
        sum(max(0, r["metrics"]["inference_usd"] - r["steps"][0]["usd"]) for r in edited)
        if cost is not None and all(r["steps"][0].get("usd") is not None for r in edited)
        else None
    )

    def successes(field):
        return sum(r["grade"]["execution"].get(field) is True for r in records)

    return {
        "n": n,
        "outcomes": dict(Counter(r["status"] for r in records)),
        "successes": len(winners),
        "success_rate": None if source_only else ratio(len(winners), n),
        "wilson95": wilson(len(winners), n) if not source_only and costkind != ["no_inference"] else None,
        "first_attempt_success_rate": None
        if source_only
        else ratio(sum(r["metrics"]["first_attempt_success"] for r in records), n),
        **(
            {
                "parsed": successes("syntax"),
                "parser_observed": sum(r["grade"]["execution"].get("syntax") is not None for r in records),
            }
            if any("syntax" in r["grade"]["execution"] for r in records)
            else {}
        ),
        "builds": successes("build"),
        "runtimes": successes("runtime"),
        "publications": successes("publication"),
        "publication_observed": sum(
            r["grade"]["execution"].get("publication") is not None for r in records
        ),
        "passed": passed,
        "requirements": total,
        "verified_fraction": None if source_only else ratio(passed, total),
        "cost_kind": costkind,
        "inference_usd": cost,
        "cost_per_success_usd": ratio(cost, len(winners)) if cost is not None else None,
        "median_success_seconds": statistics.median(r["metrics"]["wall_seconds"] for r in winners)
        if winners
        else None,
        "requirements_per_dollar": ratio(passed, cost),
        "requirements_per_minute": None if source_only else ratio(60 * passed, duration),
        "modifications": len(mods),
        "regressions": regressions,
        "regression_rate": ratio(regressions, verified),
        "modifications_with_regressions": sum(bool(h["regressions"]) for h in histories),
        "regressions_per_modification": ratio(regressions, len(mods)),
        "cumulative_retention": ratio(sum(len(h["retained"]) for h in histories), old),
        "cost_per_successful_modification": ratio(
            mod_cost, sum(s["grade"]["status"] == "success" for s in mods)
        )
        if mod_cost is not None
        else None,
    }


def aggregate(records):
    groups = {}
    for r in records:
        c = r["configuration"]
        key = (
            r["experiment"],
            c["task"],
            c["task_version"],
            c["task_sha256"],
            c["documentation"],
            c["cli"],
            digest(c["model_config"]),
            c["workflow_version"],
            c["track"],
            c["environment"],
            c["sdk"],
            c["model"],
            c["workflow"],
            c["seconds"],
            c["max_cost"],
            c["variant"],
            c["agent"],
            c.get("vm_source_only", False),
            c.get("local_context"),
            c.get("local_device"),
            c.get("parser_image"),
        )
        groups.setdefault(key, []).append(r)
    rows = []
    for rs in groups.values():
        c = rs[0]["configuration"]
        rows.append({"experiment": rs[0]["experiment"], "configuration": c, **summary(rs)})
    for a in rows:

        def comparable(b):
            return (
                all(
                    a["configuration"][k] == b["configuration"][k]
                    for k in ("task_sha256", "track", "agent", "seconds", "max_cost", "assets", "domain")
                )
                and a["experiment"] == b["experiment"]
                and a["cost_kind"] == b["cost_kind"]
            )

        def eligible(r):
            return r["cost_per_success_usd"] is not None and r["cost_kind"] != ["no_inference"]

        a["pareto"] = (
            None
            if not eligible(a)
            else not any(
                comparable(b)
                and eligible(b)
                and b["success_rate"] >= a["success_rate"]
                and b["cost_per_success_usd"] <= a["cost_per_success_usd"]
                and (
                    b["success_rate"] > a["success_rate"]
                    or b["cost_per_success_usd"] < a["cost_per_success_usd"]
                )
                for b in rows
            )
        )
    return rows
