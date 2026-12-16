"""Defense in depth. Public export is allowlisted separately."""

import os
import re

RULES = [
    r"(?i)\b(?:sk|ghp|github_pat|xox[baprs]|AIza)[_-]?[A-Za-z0-9._-]{14,}",
    r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+",
    r"(?i)\b(?:bearer\s+|(?:api[_-]?key|password|token|secret|authorization)\s*[:=]\s*['\x22]?)[^\s'\x22,}]+",
    r"(?:/(?:Users|home|private/var|var/folders)/|[A-Za-z]:\\Users\\)[^\s'\x22]*",
    r"(?i)\b(?:https?|wss?|file|ftp)://[^\s'\x22<>]+",
    r"(?i)[\w.+-]+@[\w.-]+\.[a-z]{2,}",
    r"\b(?:10\.\d+|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d+\.\d+\b",
]


def redact(value):
    if isinstance(value, dict):
        return {
            k: "[redacted]"
            if re.fullmatch(r"(?i).*?(api[_-]?key|password|secret|token|authorization|cookie)", k)
            else redact(v)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [redact(v) for v in value]
    if not isinstance(value, str):
        return value
    for name in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY"):
        if len(key := os.environ.get(name, "")) >= 8:
            value = value.replace(key, "[redacted]")
    for word in os.environ.get("MB_REDACT", "").split("|"):
        if word:
            value = value.replace(word, "[redacted]")
    for regex in RULES:
        value = re.sub(regex, "[redacted]", value)
    return value
