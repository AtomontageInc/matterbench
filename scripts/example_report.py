"""Rebuild the checked-in trial table and static report from the reviewed example archives."""

import csv
import hashlib
import io
import json
import tempfile
from pathlib import Path

from matterbench import PKG
from matterbench.experiment_index import experiment_index
from matterbench.bundles import open_example
from matterbench.core import read, write, digest, encode
from matterbench.offline import strip_wrapping
from matterbench.edits import apply_edits
from matterbench.assembly import assemble, tool_digest
from matterbench.grading import aggregate
from matterbench.measurements import call_rows, check_rows, write_table
from matterbench.privacy import redact
from matterbench.railway import NOTE, annotated_rows, released_corrections


EXAMPLE = [["wall", 7, 0, 4, 3, 2, 0.2, "ivory"], ["lamp", 7, 2, 4]]


def reconstruction(folder, meta, result):
    """Check command provenance and return one transparent row per archived edit."""
    c = result["configuration"]
    workflow = c["workflow"]
    if workflow not in ("edits", "assembly"):
        return []
    if c["toolkit_sha256"] != tool_digest(workflow) or c["grammar_sha256"] != digest(
        (PKG / "guides" / (workflow + ".gbnf")).read_bytes()
    ):
        raise ValueError("Restore the documented editor version for this reconstruction")
    guide = meta["instructions"][c["guide_key"]]
    if digest(guide) != c["documentation"]:
        raise ValueError("Missing or modified technical guide")
    world = None
    assembly_source = None
    rows = []
    for step in result["steps"]:
        n = step["turn"]
        src = folder / result["id"] / step["artifact"]
        response = strip_wrapping((src / "response.txt").read_text())
        (edit,) = [e for e in read(src / "tools.json") if e["tool"] == "edit_scene"]
        (call,) = [e for e in read(src / "calls.json") if e["event"] == "request"]
        turns = meta["tasks"][c["task"]]["turns"]
        if not call["prompt"].startswith("<|im_start|>system\n" + guide + "<|im_end|>"):
            raise ValueError("Unexpected system prompt")
        if turns[n - 1]["prompt"] not in call["prompt"] or any(
            t["prompt"] in call["prompt"] for t in turns[n:]
        ):
            raise ValueError("The scheduled brief does not match the model request")
        if edit["before"] != (digest(world) if world is not None else None):
            raise ValueError("Previous state does not match tool log")
        try:
            commands = json.loads(response)
        except (ValueError, RecursionError):
            commands = None
        reason = None
        try:
            if workflow == "assembly":
                assembly_source, world = assemble(assembly_source, response)
            else:
                world = apply_edits(world, response)
            expected = encode(world)
            outcome = "ok"
        except (ValueError, TypeError, OverflowError, RecursionError) as error:
            expected = encode({"rejected_edits": response})
            outcome = "build_error"
            reason = redact(str(error))[:300]
        after = digest(world) if world is not None else None
        if outcome != edit["status"] or edit["after"] != after:
            raise ValueError("Archived execution and reconstructed transaction disagree")
        (attempt,) = (a for a in result["attempt_log"] if a["path"] == step["artifact"])
        if edit.get("response") != reason or attempt.get("edit_error") != reason:
            raise ValueError("Reconstructed edit rejection disagrees with the archive")
        name = "world.json" if outcome == "ok" else "world.json.txt"
        if digest(expected.encode()) != step["source_sha256"] or (src / name).read_text() != expected:
            raise ValueError("Reconstructed scene disagrees with archived bytes")
        grade = step["grade"]
        history = grade["preservation"]
        parts = world["parts"] if world is not None else []
        rows.append(
            dict(
                run=result["id"],
                experiment=result["experiment"],
                variant=c["variant"],
                task=c["task"],
                workflow=workflow,
                model=c["model"],
                guide=c.get("documentation_variant", "base"),
                seed=c["sample_seed"],
                turn=n,
                status=grade["status"],
                latest=grade["latest"],
                batch=outcome,
                rejection=reason,
                commands=len(commands) if isinstance(commands, list) else None,
                exact_example=commands == EXAMPLE,
                rendered=grade["execution"]["render"],
                committed_parts=len(parts),
                distinct_parts=len({encode(p) for p in parts}),
                unchanged_parts=step["geometry"]["unchanged_parts"],
                previous_parts=step["geometry"]["previous_parts"],
                passed=grade["passed"],
                failed=grade["failed"],
                pending=grade["review"],
                criteria=grade["total"],
                passed_ids=" ".join(x["id"] for x in grade["checks"] if x["status"] == "pass"),
                prior_passes=history["previous_passes"],
                retained=len(history["retained"]),
                regressions=len(history["regressions"]),
                unverified=len(history["unverified"]),
                seconds=step["seconds"],
                cumulative_seconds=step["cumulative_seconds"],
                call_seed=call["seed"],
                response_sha256=digest(response.encode()),
                source_sha256=step["source_sha256"],
            )
        )
    return rows


def build(examples):
    corrections = released_corrections()
    steps = []
    runs = []
    calls = []
    checks = []
    experiments = {}
    checksums = []
    for archive in sorted(examples.glob("exp-*.zip")):
        with tempfile.TemporaryDirectory() as td:
            folder = open_example(archive, Path(td) / "bundle")
            meta = read(folder / "experiment.json")
            if meta["id"] != archive.stem:
                raise ValueError("Filename must match archived experiment")
            experiments[meta["id"]] = meta
            for rid in meta["runs"]:
                r = read(folder / rid / "result.json")
                scheduled = meta["tasks"][r["configuration"]["task"]]
                edits, observations = annotated_rows(
                    r, reconstruction(folder, meta, r), list(check_rows(r, scheduled)), corrections
                )
                steps.extend(edits)
                checks.extend(observations)
                requests = list(call_rows(folder, r))
                if len(requests) != r["metrics"]["model_calls"]:
                    raise ValueError(f"{rid}: missing or repeated model request")
                calls.extend(requests)
                runs.append(r)
        with archive.open("rb") as f:
            checksums.append(hashlib.file_digest(f, "sha256").hexdigest() + "  " + archive.name)
    if not runs:
        raise ValueError("Missing example archives")
    if steps:
        write_table(examples / "edits.csv", steps)
    if calls:
        write_table(examples / "calls.csv", calls)
    write_table(examples / "checks.csv", checks)
    runs.sort(key=lambda r: r["started"])
    groups = aggregate(runs)
    write(examples / "summary.json", groups)
    write(examples / "SHA256SUMS", "\n".join(checksums) + "\n")
    data = io.StringIO(newline="")
    writer = csv.writer(data, lineterminator="\n")
    writer.writerow(
        [
            "run",
            "started_utc",
            "commit",
            "dirty",
            "kind",
            "task",
            "version",
            "environment",
            "sdk",
            "track",
            "model",
            "workflow",
            "guide",
            "seed",
            "outcome",
            "verified",
            "failed",
            "review",
            "wall_s",
            "calls",
            "input_tokens",
            "output_tokens",
            "cached_tokens",
            "cost_kind",
            "inference_usd",
            "completed_snapshots",
            "attempts",
            "vm_source_only",
            "syntax",
            "compiler",
            "build",
            "runtime",
            "render",
            "experiment",
            "variant",
            "seconds_limit",
            "output_limit",
            "task_sha256",
            "guide_sha256",
            "weights_sha256",
            "last_step_source_sha256",
            "reviewed_verified",
            "correction",
        ]
    )
    for r in runs:
        c, g, m = r["configuration"], r["grade"], r["metrics"]
        host = experiments[r["experiment"]]["host"]
        writer.writerow(
            [
                r["id"],
                r["started"],
                host["commit"],
                host["dirty"],
                r["kind"],
                c["task"],
                c["task_version"],
                c["environment"],
                c["sdk"],
                c["track"],
                c["model"],
                c["workflow"],
                c.get("documentation_variant", "base"),
                c.get("sample_seed"),
                r["status"],
                g["passed"],
                g["failed"],
                g["review"],
                m["wall_seconds"],
                m["model_calls"],
                m["input_tokens"],
                m["output_tokens"],
                m["cached_tokens"],
                m["cost_kind"],
                m["inference_usd"],
                len(r["steps"]),
                len(r["attempt_log"]),
                c.get("vm_source_only", False),
                *[
                    g["execution"].get(name)
                    for name in ("syntax", "compiler", "build", "runtime", "render")
                ],
                r["experiment"],
                c["variant"],
                c["seconds"],
                c["model_config"].get("max_output"),
                c["task_sha256"],
                c["documentation"],
                c["model_config"].get("sha256"),
                r["steps"][-1].get("source_sha256") if r["steps"] else None,
                g["passed"] - int(r["id"] in corrections),
                NOTE if r["id"] in corrections else "",
            ]
        )
    write(examples / "trials.csv", data.getvalue())
    write(examples / "report.html", experiment_index(experiments, runs, groups, bool(steps), bool(calls)))
    print(f"{len(experiments)} archives, {len(runs)} runs, {len(groups)} groups")


if __name__ == "__main__":
    build(Path("examples"))
