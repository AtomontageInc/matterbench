"""Persist pessimistic reservations *before* each network call. Never retry ambiguous requests."""

import math
import time
from decimal import Decimal
from .core import append, lines


class Halt(Exception):
    def __init__(self, status, reason):
        super().__init__(reason)
        self.status = status


class Clock:
    def __init__(self, seconds):
        self.start = time.monotonic()
        self.limit = seconds

    def elapsed(self):
        return round(time.monotonic() - self.start, 4)

    def left(self):
        s = self.limit - self.elapsed()
        if s <= 0:
            raise Halt("timeout", "Trial wall-clock allowance exhausted")
        return s


def money(rule, prompt, output, cached=0):
    rates = rule["usd_per_million"]
    if not (0 <= cached <= prompt <= rule["max_input"] and 0 <= output <= rule["max_output"]):
        raise Halt("usage_unknown", "Usage outside declared envelope. Reconcile before resuming.")
    return float(
        sum(
            Decimal(str(rates[k])) * n
            for k, n in [("input", prompt - cached), ("cached", cached), ("output", output)]
        )
        / Decimal(1_000_000)
    )


def ceiling(rule):
    for k in ("max_input", "max_output"):
        if type(rule.get(k)) is not int or rule[k] <= 0:
            raise ValueError(f"Configure {k} first")
    rates = rule.get("usd_per_million", {})
    for k in ("input", "output", "cached"):
        v = rates.get(k)
        if type(v) not in [int, float] or not math.isfinite(v) or v < 0 or (not v and k != "cached"):
            raise ValueError(f"Configure a verified price for {k}")
    if not rule.get("model") or not rule.get("pricing_date"):
        raise ValueError("Configure model ID and pricing_date")
    return max(money(rule, rule["max_input"], rule["max_output"], n) for n in (0, rule["max_input"]))


class Ledger:
    def __init__(self, path, run, local, total):
        self.path, self.run, self.local, self.total = path, run, local, total

    def reserve(self, amount):
        if not math.isfinite(amount) or amount <= 0:
            raise ValueError("Invalid call reservation")
        entries = lines(self.path)
        last = {e["call"]: e for e in entries}
        if any(e["kind"] == "reserve" for e in last.values()):
            raise Halt("usage_unknown", "Unsettled request. No further API calls in this experiment.")
        for trial, limit in [(True, self.local), (False, self.total)]:
            used = sum(Decimal(str(e["usd"])) for e in last.values() if not trial or e["run"] == self.run)
            if used + Decimal(str(amount)) > Decimal(str(limit)):
                raise Halt(
                    "budget_exhausted",
                    ("Trial" if trial else "Experiment") + " cannot reserve worst-case next request",
                )
        cid = len(last) + 1
        append(self.path, kind="reserve", run=self.run, call=cid, usd=amount)
        return cid

    def settle(self, cid, usd, **usage):
        reservation = lines(self.path)[-1]
        if (
            reservation["kind"] != "reserve"
            or reservation["call"] != cid
            or reservation["run"] != self.run
            or not 0 <= usd <= reservation["usd"]
        ):
            raise Halt("usage_unknown", "Unreconciled reservation")
        append(self.path, kind="settled", run=self.run, call=cid, usd=usd, **usage)
