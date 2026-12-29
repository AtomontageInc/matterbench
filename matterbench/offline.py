"""Optional offline models. Isolated CLI process, fixed weights, no agent tools."""

import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from .adapters import GUIDES, limited
from .budget import Halt
from .core import append, read, write
from .privacy import redact

WEIGHTS = read(GUIDES / "weights.json")


def pinned(alias, rule):
    source = WEIGHTS.get(alias)
    return source is not None and rule == {
        "provider": "llama.cpp",
        "model": source["model"],
        "sha256": source["sha256"],
        "max_output": source.get("max_output", 1400),
        "temperature": 0.45,
    }


def weight_path(source):
    return Path(os.environ.get("MB_WEIGHTS_DIR", ".cache")) / source["filename"]


def weight_status():
    """Inspect local file sizes for doctor. Inference still checks each digest."""
    status = {}
    for alias, source in WEIGHTS.items():
        path = weight_path(source)
        try:
            if not path.is_file():
                status[alias] = "missing"
            elif path.stat().st_size != source["length"]:
                status[alias] = "wrong size"
            else:
                status[alias] = "present, hash unchecked"
        except OSError:
            status[alias] = "inaccessible"
    return status


def checked_weights(c):
    alias = c["model"]
    if not pinned(alias, c["model_config"]):
        raise Halt("blocked", "Unexpected model configuration")
    source = WEIGHTS[alias]
    path = weight_path(source)
    if not path.is_file():
        raise Halt(
            "infrastructure_error", f"Run python scripts/fetch_model.py {alias} to download the pinned GGUF"
        )
    with path.open("rb") as f:
        if (
            path.stat().st_size != source["length"]
            or hashlib.file_digest(f, "sha256").hexdigest() != source["sha256"]
        ):
            raise Halt("blocked", "GGUF SHA-256 mismatch")
    return path.resolve()


def strip_wrapping(text):
    text = text.strip().removesuffix("[end of text]").strip()
    match = re.fullmatch(r"```(?:json|javascript|js|lua)?\s*\n(.*)\n```", text, re.S)
    return match.group(1).strip() if match else text


def context_tokens(c):
    """Keep earlier defaults and reject a job outside the known model window."""
    limit = WEIGHTS[c["model"]].get("context_cap", 16384)
    preferred = 16384 if c["workflow"] == "assembly" else 8192
    requested = c.get("local_context", min(preferred, limit))
    if type(requested) is not int or requested not in (8192, 16384) or requested > limit:
        raise ValueError(f"Unsupported context window for {c['model']}")
    return requested


def infer(c, system, prompt, turn, revision, clock, path):
    exe = shutil.which("llama-completion")
    if not exe:
        raise Halt("infrastructure_error", "llama-completion missing")
    rule = c["model_config"]
    device = c.get("local_device", "cpu")
    if device not in ("cpu", "metal"):
        raise Halt("blocked", "Unexpected llama.cpp device")
    model = checked_weights(c)
    seed = (c["sample_seed"] + 1009 * (turn - 1) + revision - 1) % (2**31)
    formatted = f"<|im_start|>system\n{system}<|im_end|>\n<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n"
    log = path / "calls.jsonl"
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        write(tmp / "prompt", formatted)
        args = [
            exe,
            "--offline",
            "--no-display-prompt",
            "--no-conversation",
            "--no-warmup",
            "--no-context-shift",
            *(["--device", "MTL0", "-ngl", "99"] if device == "metal" else ["-ngl", "0"]),
            "--threads",
            "4",
            "-m",
            str(model),
            "-c",
            str(context_tokens(c)),
            "-n",
            str(rule["max_output"]),
            "-s",
            str(seed),
            "--temp",
            str(rule["temperature"]),
            "-f",
            "prompt",
        ]
        if c["workflow"] in ("structured", "edits", "assembly"):
            grammar = "world.gbnf" if c["workflow"] == "structured" else c["workflow"] + ".gbnf"
            args += ["--grammar-file", str(GUIDES / grammar)]
        append(
            log,
            event="request",
            seed=seed,
            model=rule["model"],
            prompt=redact(formatted),
            args=redact(
                " ".join(args[1:])
                .replace(str(model), (Path(".cache") / model.name).as_posix())
                .replace(str(GUIDES), "matterbench/guides")
            ),
        )
        try:
            rc, out, err = limited(
                args, clock.left(), cwd=td, env={"HOME": td, "PATH": "/usr/bin:/bin", "TMPDIR": td}
            )
        except Halt as exc:
            if exc.status == "timeout":
                # The worker may already have emitted tokens. Retain them only as inert failure evidence.
                cause = exc.__cause__
                partial = cause.stdout if isinstance(cause, subprocess.TimeoutExpired) else None
                if partial:
                    write(path / "partial-response.txt", redact(partial.decode(errors="replace")))
                append(
                    log,
                    event="timeout",
                    seconds=round(time.monotonic() - start, 4),
                    bytes=len(partial or b""),
                )
                raise Halt(
                    "timeout",
                    f"Local llama.cpp generation on {device} exceeded the trial time limit. "
                    "Use --max-time to plan a separate run with more time.",
                ) from exc
            raise
    text = out.decode(errors="replace")
    stats = err.decode(errors="replace")
    write(path / "response.txt", redact(text))
    if rc:
        raise Halt("provider_error", redact(stats[-550:]))

    def metric(regex):
        match = re.search(regex, stats)
        return int(match[1]) if match else None

    n = metric(r"prompt eval time\s*=[^\n]+?/\s*(\d+) tokens")
    predicted = metric(r"\s+eval time\s*=[^\n]+?/\s*(\d+) runs")
    # llama-completion can sample one token more than it evaluates. Its
    # performance counters alone do not provide an authoritative stop reason.
    capped = (
        predicted is not None
        and predicted + 1 >= rule["max_output"]
        and not text.rstrip().endswith("[end of text]")
    )
    append(
        log,
        event="response",
        seconds=round(time.monotonic() - start, 4),
        input_tokens=n,
        output_tokens=predicted,
        cached_tokens=0,
        possible_output_limit=capped,
        accounting="llama.cpp prompt tokens and evaluation runs, excludes unsampled terminal tokens",
    )
    if capped:
        print(f"  Local output may have hit the {rule['max_output']}-token limit. Check response.txt.")
    source = strip_wrapping(text)
    if not source:
        raise Halt("generation_error", "Local llama.cpp returned an empty completion")
    return source
