"""A script-free version of the coordinate follow-up with both tasks and all pairs."""

from html import escape as h

from .articles import article
from .field_article import links, table, outcomes

TITLES = {"signal": "Signal Rock", "village": "The Fishing Village"}
GUIDES = {"base": "Original", "axes": "Clarified"}
CHECKS = {
    "walk": "Walk forward",
    "spin": "Rotating beam",
    "switch": "Toggle light",
    "interiors": "Two interiors",
}


def task_section(task, result):
    support, pairs, checks = [], [], []
    for key, label in GUIDES.items():
        d = result[key]
        lower, upper = d["wilson95"]
        support.append(
            (
                label,
                outcomes(d["support"]),
                f"{100 * lower:.1f}–{100 * upper:.1f}%",
                d["distinct_sources"],
                f"{d['input_tokens']:,}" if d["input_tokens"] is not None else "Unknown",
                d["measured_inputs"],
            )
        )
    for p in result["pairs"]:
        pairs.append((p["seed"], p["base_support"], p["axes_support"]))
    for key, name in CHECKS.items():
        if key in result["base"]["criteria"]:
            checks.append((name, *(outcomes(result[k]["criteria"][key]) for k in GUIDES)))
    a, b = result["base"], result["axes"]
    j = result["joint"]
    secondary = (
        f"All three actions passed together in {a['complete_auto']} of 10 original and {b['complete_auto']} of 10 clarified attempts."
        if task == "signal"
        else "This is the original fixed route into two houses. Seven other criteria need human review."
    )
    return f"""<section>
    <div class="eyebrow">10 fresh seed pairs</div><h2>{TITLES[task]}</h2>
    <p>We verified a floor under the player in <strong>{a["support"]["pass"]} of 10</strong> original trials and <strong>{b["support"]["pass"]} of 10</strong> trials with the clarification. The difference was {result["difference_pp"]:g} percentage points.</p>
    {table(f"{TITLES[task]} · Initial support at the player’s feet", ("Guide", "Pass / fail / unknown", "95% interval", "Distinct sources", "Input tokens", "Inputs measured"), support)}
    <p>Both guides had verified support for {j["both"]} seeds. Only the original did for {j["base_only"]}, only the clarified guide did for {j["axes_only"]}, and neither did for {j["neither"]}. Unobserved trials count toward the denominator.</p>
    {table(f"{TITLES[task]} · Initial support by seed", ("Seed", "Original", "Clarified"), pairs)}
    <p>{secondary}</p>
    {table(f"{TITLES[task]} · Secondary checks, shown as pass / fail / unobserved", ("Action", "Original", "Clarified"), checks)}
    {links(("../index.html#axes/" + task, "Compare the builds"), ("../index.html#field/" + task, "Field study"))}
    </section>"""


def render(data):
    report = data["axes"]
    lead = "We tested whether explaining height and depth helped Qwen3 4B put the floor beneath the player. The follow-up used 40 new trials across two tasks."
    body = f"""<p>Some early villages put the floor metres above the player. The original guide already said that Y points up. For half the new trials we added this paragraph to the technical guide.</p>
    <blockquote>{h(report["added_guidance"])}</blockquote>
    <p>Both guides used the same user request, route, assembly kit, model and output budget on a given seed. We checked the recorded inputs and recomputed initial support from the saved scene. The starting point must be within a floor’s horizontal bounds, with less than 5 cm between the feet and the top of the floor. A project that never ran and rendered supplies no observation.</p>
    {"".join(task_section(k, report["tasks"][k]) for k in TITLES)}
    <section><h2>Interpretation and reproduction</h2>
    <p>We chose the two tasks and the model after inspecting errors in the original study. We fixed the new allocation and measures before generating these samples. This exploratory comparison stays separate from the original estimates.</p>
    <p>Floor support alone does not establish that a player can move. A longer guide changes the token positions and emphasis as well as the wording. The descriptive 95% Wilson intervals ignore repeated outputs and shared prompts. Matching seeds organizes the comparisons. It does not ensure independent or equivalent generations.</p>
    {links(("sessions.csv", "Every trial"), ("pairs.csv", "All matched seeds"), ("results.json", "Results JSON"), ("../AXES_PROTOCOL.md", "Protocol"), ("../axes-plan.json", "Allocation"), ("../REPRODUCIBILITY.md", "Reproduction"))}
    </section>"""
    return article("Which way is up?", "Coordinate study · Exploratory follow-up", lead, body, data)
