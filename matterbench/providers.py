"""One-turn source generation and optional visual judging. No filesystem or shell tools."""

import base64
import http.client
import json
import os
import subprocess
import sys
import time

from .budget import Halt, ceiling, money
from .core import append, encode, write
from .privacy import redact

KEYS = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY"}


def payload(rule, system, prompt, images):
    provider = rule["provider"]
    parts = [{"type": "text", "text": prompt}]
    for path in images:
        b64 = base64.b64encode(path.read_bytes()).decode()
        if provider == "openai":
            parts.append({"type": "image_url", "image_url": {"url": "data:image/png;base64," + b64}})
        else:
            parts.append(
                {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": b64}}
            )
    msg = {"role": "user", "content": parts}
    if provider == "openai":
        return {
            "model": rule["model"],
            "max_completion_tokens": rule["max_output"],
            "store": False,
            "messages": [{"role": "system", "content": system}, msg],
        }
    if provider == "anthropic":
        return {
            "model": rule["model"],
            "max_tokens": rule["max_output"],
            "system": system,
            "messages": [msg],
        }
    raise ValueError("Unsupported provider")


def parse(rule, data):
    u = data["usage"]
    if rule["provider"] == "openai":
        output = data["choices"][0]["message"]["content"]
        prompt, completion, cached = (
            u["prompt_tokens"],
            u["completion_tokens"],
            u.get("prompt_tokens_details", {}).get("cached_tokens", 0),
        )
    else:
        output = "".join(p["text"] for p in data["content"] if p["type"] == "text")
        if u.get("cache_creation_input_tokens"):
            raise Halt("usage_unknown", "Unexpected cache write pricing")
        cached = u.get("cache_read_input_tokens", 0)
        prompt, completion = u["input_tokens"] + cached, u["output_tokens"]
    if not all(type(v) is int for v in (prompt, completion, cached)):
        raise ValueError("Invalid usage")
    return output, dict(
        input_tokens=prompt,
        output_tokens=completion,
        cached_tokens=cached,
        usd=money(rule, prompt, completion, cached),
        resolved_model=data.get("model"),
    )


def request(provider, body, timeout):
    # A killable process bounds response time even if a remote streams slowly.
    key = KEYS[provider]
    try:
        p = subprocess.run(
            [sys.executable, "-m", "matterbench.providers", provider],
            input=encode(body),
            capture_output=True,
            text=True,
            env={key: os.environ[key]},
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as e:
        raise Halt("timeout", "Provider timeout. Reservation remains open.") from e
    if p.returncode:
        raise Halt("provider_error", p.stderr[-220:] or "Provider request failed")
    return json.loads(p.stdout)


def call(rule, system, prompt, images, ledger, clock, folder):
    provider = rule["provider"]
    if not os.getenv(KEYS[provider]):
        raise Halt("credentials_missing", f"Set {KEYS[provider]}")
    ceiling_usd = ceiling(rule)
    body = payload(rule, system, prompt, images)
    # Byte count intentionally overestimates text tokenization for the supported APIs.
    # Operators must configure a verified full context and a conservative price ceiling.
    if len(encode(body).encode()) > rule["max_input"] and not images:
        raise Halt("budget_exhausted", "Request exceeds the configured conservative text allowance")
    t = time.monotonic()
    clock.left()
    cid = ledger.reserve(ceiling_usd)
    append(
        folder / "calls.jsonl",
        event="request",
        call=cid,
        model=rule["model"],
        system=redact(system),
        prompt=redact(prompt),
        images=[p.name for p in images],
        reserved=ceiling_usd,
    )
    try:
        output, usage = parse(rule, request(provider, body, clock.left()))
        ledger.settle(cid, **usage)
    except (ValueError, TypeError, KeyError, IndexError) as e:
        raise Halt("usage_unknown", "Unusable provider response. Reservation remains open.") from e
    append(
        folder / "calls.jsonl", event="response", call=cid, **usage, seconds=round(time.monotonic() - t, 4)
    )
    if not isinstance(output, str) or not output.strip():
        raise Halt("generation_error", "Empty source response")
    write(folder / "response.txt", redact(output))
    return output, usage


if __name__ == "__main__":
    provider = sys.argv[1]
    key = os.environ[KEYS[provider]]
    host, path, headers = (
        ("api.openai.com", "/v1/chat/completions", {"Authorization": "Bearer " + key})
        if provider == "openai"
        else ("api.anthropic.com", "/v1/messages", {"x-api-key": key, "anthropic-version": "2023-06-01"})
    )
    try:
        con = http.client.HTTPSConnection(host, timeout=180)
        con.request(
            "POST",
            path,
            body=sys.stdin.buffer.read(),
            headers={**headers, "Content-Type": "application/json"},
        )
        r = con.getresponse()
        if r.status != 200:
            sys.exit(f"Provider returned HTTP {r.status} (no retry)")
        sys.stdout.buffer.write(r.read(8_000_000))
    except Exception as e:
        sys.exit(f"Provider transport failed: {type(e).__name__}")
