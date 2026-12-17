"""Extend only the registered Virtual Matter tools in the new comparison."""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import condition
import library

condition.verify()
sys.path.insert(0, str(condition.BASE))
sys.path.insert(1, str(condition.CAPTURE.parent))
import project as bridge  # noqa: E402 -- frozen modules must take precedence
from vm_capture import capture_still, guest_request  # noqa: E402

slot, separator, arm = bridge.BASE.name.partition("-")
if not separator or arm != bridge.KIND:
    raise ValueError("Project name must match the assigned environment")
enabled = condition.assigned(slot, arm)
docs = (
    library.open_library(bridge.BASE.parent / library.PACKAGE_NAME, condition.MANIFEST) if enabled else {}
)
original_vm = bridge.vm


class SettledBrowser(bridge.Browser):
    def act(self, args):
        args.update(guest_request(args))
        return super().act(args)


def vm(name, args):
    if name == "skill" and enabled:
        topic = args.get("topic")
        if set(args) != {"topic"} or not isinstance(topic, str) or topic not in docs:
            raise ValueError("Choose a topic from the project index")
        return [bridge.text(docs[topic])]
    if name != "capture":
        return original_vm(name, args)
    dest = bridge.LOG / f"editor-{time.time_ns()}.png"
    command = ["screenshot"]
    for key in ("at", "rot", "target", "distance", "client"):
        if key in args:
            command.extend(["--" + key, str(args[key])])

    def render(target):
        result = bridge.invoke([*command, "--out", str(target)], timeout=110)
        if result["exit"] != 0:
            raise RuntimeError(json.dumps(result))

    receipt = capture_still(dest, render, remaining=lambda: bridge.timing()["remaining_s"])
    items = bridge.picture(dest.read_bytes())
    dest.unlink()
    return [*items, bridge.text({"camera": receipt})]


if arm == "vm":
    bridge.vm = vm
    bridge.Browser = SettledBrowser
    for tool in bridge.methods:
        if tool["name"] in ("capture", "guest"):
            tool["description"] += " Images include an automatic two-second settling delay."
if enabled:
    method = bridge.tool(
        "skill",
        "Read the assigned project's draft Virtual Matter reference. Start with index.",
        {"topic": {"type": "string", "enum": list(docs)}},
        ["topic"],
    )
    method["annotations"]["readOnlyHint"] = True
    bridge.methods.append(method)

if __name__ == "__main__":
    bridge.run()
