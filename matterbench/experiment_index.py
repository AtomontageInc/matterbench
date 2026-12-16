"""Build the experiment list from the verified records, including in an extracted release."""

import statistics
from collections import Counter
from html import escape

from . import PKG
from .core import read
from .railway import released_corrections


def experiment_index(experiments, records, groups, edits, calls=True):
    runs = sorted(records, key=lambda r: r["started"])
    corrections = released_corrections()
    rows = []
    for ex in sorted(experiments.values(), key=lambda e: e["started"], reverse=True):
        eid = escape(ex["id"])
        subset = [r for r in runs if r["experiment"] == ex["id"]]
        outcome = ", ".join(
            f"{n} {k.replace('_', ' ')}" for k, n in Counter(r["status"] for r in subset).items()
        )
        workflows = []
        for g in groups:
            if g["experiment"] != ex["id"]:
                continue
            c = g["configuration"]
            items = [
                r
                for r in subset
                if all(
                    r["configuration"][k] == c[k]
                    for k in (
                        "task",
                        "workflow",
                        "environment",
                        "model",
                        "track",
                        "documentation",
                        "sdk",
                        "seconds",
                        "max_cost",
                    )
                )
            ]
            median = statistics.median(r["metrics"]["wall_seconds"] for r in items)
            details = " · ".join([c["task"], c["environment"], c["model"], c["workflow"]])
            if c.get("documentation_variant"):
                details += " · guide " + c["documentation_variant"]
            if g.get("parser_observed"):
                details += f" · syntax accepted {g['parsed']}/{g['parser_observed']}"
            success = f"{g['successes']}/{g['n']}"
            checks = f"{g['passed']}/{g['requirements']}"
            removed = sum(r["id"] in corrections for r in items)
            if removed:
                checks = f"{g['passed'] - removed}/{g['requirements']} after review ({checks} recorded)"
            if c.get("vm_source_only"):
                details += " · source only"
                success = checks = "Untested"
            workflows.append(
                f"<tr><td>{escape(details)}</td><td>{success}</td><td>{checks}</td><td>{median:.2f} s</td></tr>"
            )
        commit = ex["host"]["commit"]
        revision = commit[:10] if commit else "no commit"
        if ex["host"]["dirty"]:
            revision += " + uncommitted changes"
        label = "Model output" if subset[0]["kind"] == "model" else "Authored controls"
        variant = " · ".join(sorted({escape(r["configuration"]["variant"]) for r in subset}))
        note = ""
        if any(r["id"] in corrections for r in subset):
            note = (
                "<p><strong>Railway correction.</strong> Three players started underground and never moved. "
                "The original test used only their final height. No build descended on replay. "
                'See the correction columns in the <a href="checks.csv">checks table</a>. '
                "The archive and grouped JSON retain the original grades.</p>"
            )
        rows.append(f"""<section class="card" id="{eid}">
          <b>{label} · {variant} · {len(subset)} trial{"s" if len(subset) != 1 else ""} · {escape(revision)}</b>
          <h2>{eid}</h2><p>{escape(outcome)}</p>{note}
          <section class="scroll" tabindex="0" aria-label="Results for {eid}"><table><thead><tr><th>Task · environment · model · workflow</th><th>Success</th><th>Verified</th><th>Median</th></tr></thead>
          <tbody>{"".join(workflows)}</tbody></table></section>
          <details><summary>Recorded invocation</summary><pre>{escape(ex["command"])}</pre></details>
          <a href="{eid}.zip" download>Download the complete experiment</a>
        </section>""")
    edit_link = '<a href="edits.csv">Reconstructed edits</a> · ' if edits else ""
    call_link = '<a href="calls.csv">Model calls</a> · ' if calls else ""
    name = escape(read("benchmark.json")["name"])
    styles = (PKG / "web/report.css").read_text()
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="color-scheme" content="dark"><title>{name} · Experiment index</title>
    <style>{styles} .card{{margin:20px auto;padding:clamp(12px,3vw,24px)}}.card h2{{color:#f0f3f4;overflow-wrap:anywhere}}table{{border-collapse:collapse;min-width:540px;width:100%;font-size:14px}}
    th,td{{padding:8px 6px;border-bottom:1px solid #30393e;text-align:left}}th{{background:#222b30}}.scroll{{overflow:auto}}details{{margin:16px auto}}</style>
    <main><b>{name} / EXPERIMENT INDEX</b>
    <h1>{len(runs)} recorded trials across {len(experiments)} experiments</h1>
    <p>Inspect each group separately. Success counts fully verified trials. Verified counts passed checks across all attempts' final outcomes. Medians include failures and timeouts. Controls test the harness. Blocked editors give no evidence of relative platform quality.</p>
    <a href="trials.csv">Trial table</a> · <a href="checks.csv">Checks by turn</a> · {call_link}{edit_link}<a href="COLUMNS.md">Data dictionary</a> · <a href="summary.json">Grouped results</a> · <a href="SHA256SUMS">Archive hashes</a>
    {"".join(rows)}</main></html>"""
