"""Replay all eligible archived scenes, including tests on the preceding version of each edit."""

import argparse
from contextlib import nullcontext
import shutil
import tempfile
from pathlib import Path

from matterbench.audit import audit, PILOT_REVISION
from matterbench.core import digest, read, write
from matterbench.privacy import redact

# Only this first catalog used the original evolving task. No historical code is loaded.
EARLY = "exp-1954cd23e15e-001"
REVISION = PILOT_REVISION


def comparison(reports):
    """Keep content, decisions and paired descent paths. Omit machine and timing details."""
    data = {}
    for report in reports:
        key = report["experiment"]
        if key in data or report["differences"] != sum(bool(s["changes"]) for s in report["snapshots"]):
            raise ValueError(f"Bad regrade inventory for {key}")
        data[key] = {
            "inventory": report["inventory_sha256"],
            "skipped": report["skipped"],
            "snapshots": [
                {
                    k: s.get(k)
                    for k in ("run", "turn", "source_sha256", "status", "changes", "descent", "peer_motion")
                }
                for s in report["snapshots"]
            ],
        }
    return data


def transition_decisions(rows):
    """Compare both measured states of every incoming check, even for an inconclusive edit."""
    data = {}
    for row in rows:
        key = (row["run"], row["turn"])
        checks = {
            req["id"]: (req["before"]["status"], req["after"]["status"], req["change"])
            for req in row["requirements"]
        }
        if key in data or len(checks) != len(row["requirements"]):
            raise ValueError(f"Duplicated transition or requirement for {key}")
        data[key] = (row["before_sha256"], row["after_sha256"], checks, row.get("before_peer_motion"))
    return data


def mismatches(expected, actual):
    return sorted(k for k in set(expected) | set(actual) if expected.get(k) != actual.get(k))


def check(out, compare_release=False, summary_only=False):
    archives = sorted(Path("examples").glob("exp-*.zip"))
    if not archives:
        raise ValueError("Fetch the example archives with python scripts/fetch_examples.py")
    checksums = Path("examples/SHA256SUMS")
    if checksums.exists():
        expected = "".join(f"{digest(a.read_bytes())}  {a.name}\n" for a in archives)
        if expected != checksums.read_text(encoding="ascii"):
            raise ValueError("Incomplete or changed archive set. Run python scripts/fetch_examples.py")
    if out.exists() and any(out.iterdir()):
        raise FileExistsError("Choose a new results directory")
    reports = []
    transitions = []
    inventories = {}
    seen = set()
    for archive in archives:
        if shutil.disk_usage(".").free < 750_000_000:
            raise OSError("Insufficient storage for browser evidence")
        revision = REVISION if archive.stem == EARLY else None
        inventories[archive.stem] = digest(archive.read_bytes())
        print(archive.stem, "·", "original task" if revision else "current task", flush=True)
        with tempfile.TemporaryDirectory() if summary_only else nullcontext() as scratch:
            path, report = audit(archive, task_revision=revision, transitions=True, evidence_dir=scratch)
        transitions.extend(report.pop("transitions"))
        for snapshot in report["snapshots"]:
            key = snapshot["run"], snapshot["turn"]
            if key in seen:
                raise ValueError("Snapshot duplicated across archives")
            seen.add(key)
        reports.append(redact(report))
        print(
            archive.name if summary_only else path,
            len(report["snapshots"]),
            "snapshots ·",
            report["differences"],
            "changes ·",
            len(report["skipped"]),
            "skipped",
            flush=True,
        )
        write(out / "independent-audits.json", reports)
        write(
            out / "transitions.json",
            dict(
                schema=1,
                host=reports[0]["host"],
                archives=inventories,
                definition="At turn n, run the incoming checks for n on both saved sources n-1 and n. A new pass means failure before and pass after. Unknowns never count as a gain.",
                transitions=redact(transitions),
            ),
        )
    changes = sum(r["differences"] for r in reports)
    for report in reports:
        for item in report["snapshots"]:
            if item["changes"]:
                print(f"{item['run']} turn {item['turn']} · {item['changes']}")
    print(
        f"{len(seen)} snapshots · {len({s[0] for s in seen})} trials · {len(transitions)} transitions · {changes} changes"
    )
    if compare_release:
        expected = comparison(read("docs/independent-audits.json"))
        actual = comparison(reports)
        reference = read("examples/transitions.json")
        versions = mismatches(reference["archives"], inventories)
        snapshots = mismatches(expected, actual)
        pairs = mismatches(
            transition_decisions(reference["transitions"]), transition_decisions(transitions)
        )
        if versions or snapshots or pairs:
            print("Release mismatch · archives", versions, "· snapshots", snapshots, "· edits", pairs)
            return 1
        print(
            "Rechecked statuses, edits, skips, differences, descents and peer motion agree with the release."
        )
        return 0
    return int(bool(changes))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True, help="New directory for regrading records")
    parser.add_argument(
        "--compare-release",
        action="store_true",
        help="Compare with the published regrade, including all reported differences",
    )
    parser.add_argument(
        "--summary-only",
        action="store_true",
        help="Keep both result tables and discard temporary browser captures after each archive",
    )
    args = parser.parse_args()
    raise SystemExit(check(args.out, args.compare_release, args.summary_only))
