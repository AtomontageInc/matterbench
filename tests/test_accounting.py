import math
from pathlib import Path

import pytest
from matterbench.budget import Clock, Halt, Ledger, ceiling, money
from matterbench.core import lines
from matterbench.providers import call, parse, payload
from matterbench.privacy import redact
from matterbench.offline import strip_wrapping

RULE = dict(
    provider="openai",
    model="model-x",
    max_input=1000,
    max_output=200,
    pricing_date="test",
    usd_per_million=dict(input=2, output=8, cached=1),
)
SAMPLE = {
    "model": "model-1",
    "choices": [{"message": {"content": "{}", "reasoning": "ignore"}}],
    "usage": {
        "prompt_tokens": 300,
        "completion_tokens": 100,
        "prompt_tokens_details": {"cached_tokens": 100},
    },
}


def test_both_envelopes(tmp_path):
    image = tmp_path / "shot.png"
    image.write_bytes(b"abc")
    assert payload(RULE, "abc", "def", [image])["messages"][1]["content"][1]["image_url"]["url"].endswith(
        "YWJj"
    )
    anth = {**RULE, "provider": "anthropic"}
    assert payload(anth, "abc", "def", [image])["messages"][0]["content"][1]["source"]["data"] == "YWJj"
    output, u = parse(RULE, SAMPLE)
    assert output == "{}" and u["usd"] == 0.0013
    output2, u2 = parse(
        anth,
        {
            "model": "model-1",
            "usage": {"input_tokens": 200, "cache_read_input_tokens": 100, "output_tokens": 100},
            "content": [{"type": "thinking", "thinking": "ignore"}, {"type": "text", "text": "{}"}],
        },
    )
    assert (output2, u2) == (output, u)


def test_ledger(tmp_path):
    cap = ceiling(RULE)
    assert cap == 0.0036
    f = tmp_path / "ledger"
    tr = Ledger(f, "x", 0.004, 0.005)
    cid = tr.reserve(cap)
    with pytest.raises(Halt, match="Unsettled"):
        Ledger(f, "y", 1, 1).reserve(0.1)
    tr.settle(cid, 0.002)
    with pytest.raises(Halt, match="Trial"):
        tr.reserve(cap)
    with pytest.raises(Halt, match="Experiment"):
        Ledger(f, "y", 1, 0.005).reserve(cap)
    tr.settle(tr.reserve(0.002), 0.002)
    assert len(lines(f)) == 4
    with pytest.raises(Halt):
        money(RULE, 1001, 90)


def test_unknown_billing_freezes_experiment(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-fixture-value")
    monkeypatch.setattr("matterbench.providers.request", lambda *a: {"usage": {}})
    ledger = Ledger(tmp_path / "ledger", "trial", 1, 1)
    with pytest.raises(Halt):
        call(RULE, "sys", "prompt", [], ledger, Clock(60), tmp_path)
    assert lines(tmp_path / "ledger")[0]["kind"] == "reserve"
    with pytest.raises(Halt, match="Unsettled"):
        ledger.reserve(0.02)


def test_credential_absent(checkout):
    f = Path("bill")
    with pytest.raises(Halt, match="OPENAI_API_KEY"):
        call(RULE, "", "", [], Ledger(f, "t", 2, 3), Clock(2), checkout)
    assert not f.exists()


def test_no_hidden_or_secret_output(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-fixture-value")
    monkeypatch.setattr("matterbench.providers.request", lambda *a: SAMPLE)
    text, usage = call(
        RULE, "sys", "test-fixture-value", [], Ledger(tmp_path / "bill", "q", 1, 1), Clock(5), tmp_path
    )
    assert text == "{}" and usage["cached_tokens"] == 100
    assert not any(
        b"ignore" in f.read_bytes() or b"test-fixture-value" in f.read_bytes() for f in tmp_path.iterdir()
    )


@pytest.mark.parametrize("v", [math.inf, -1, math.nan, 0, None])
def test_bad_prices(v):
    with pytest.raises(ValueError):
        ceiling({**RULE, "usd_per_million": {**RULE["usd_per_million"], "input": v}})


def test_redact(monkeypatch):
    monkeypatch.setenv("MB_REDACT", "PRIVATE-CUSTOMER|secret-nickname")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fixture-secret-credential")
    values = [
        "sk-123456789012345678901",
        "Bearer xxx123",
        "/Users/someone/foo",
        "https://secret.invalid/x",
        "PRIVATE-CUSTOMER",
        "secret-nickname",
        "fixture-secret-credential",
        "test@example.invalid",
        "192.168.10.1",
    ]
    cleaned = redact({"input_tokens": 33, "access_token": "sensitive", "values": values})
    assert cleaned["input_tokens"] == 33 and cleaned["access_token"] == "[redacted]"
    assert all(x not in str(cleaned) for x in values)


def test_wrapping():
    assert strip_wrapping("```json\n{}\n``` [end of text]\n") == "{}"
    assert strip_wrapping("not json") == "not json"
