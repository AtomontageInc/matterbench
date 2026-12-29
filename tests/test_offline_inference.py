"""The local source adapter never needs real weights, Docker or an editor for these tests."""

import subprocess

import pytest

from matterbench import offline, runner
from matterbench.budget import Clock, Halt
from matterbench.cli import parser
from matterbench.core import lines
from matterbench.plan import allocate, plan


def local_plan(*options):
    return plan(
        parser().parse_args(
            ["run", "--task", "signal", "--model", "qwen3-4b", "--vm-source-only", *options]
        )
    )


def fake_machine(monkeypatch, devices):
    def info(args, **kwargs):
        if args[0] == "docker":
            return "id-parser"
        return devices if "--list-devices" in args else "test build"

    monkeypatch.setattr("matterbench.plan.tool_output", info)


def test_diagnostics_follow_the_configured_cache_without_claiming_integrity(tmp_path, monkeypatch):
    monkeypatch.setenv("MB_WEIGHTS_DIR", str(tmp_path))
    monkeypatch.setattr(offline, "WEIGHTS", {"test": {"length": 5, "filename": "test.gguf"}})
    assert offline.weight_status() == {"test": "missing"}
    (tmp_path / "test.gguf").write_bytes(b"corrupt")
    assert offline.weight_status() == {"test": "wrong size"}
    (tmp_path / "test.gguf").write_bytes(b"12345")
    assert offline.weight_status() == {"test": "present, hash unchecked"}


def test_device_changes_logged_plan_and_fails_before_inference_if_missing(checkout, monkeypatch):
    fake_machine(monkeypatch, "BLAS: Accelerate")
    cpu = local_plan()
    metal = local_plan("--local-device", "metal")
    assert "local_device" not in cpu["jobs"][0]
    assert metal["jobs"][0]["local_device"] == "metal"
    assert "--local-device metal" in metal["command"] and cpu["plan_id"] != metal["plan_id"]
    monkeypatch.setattr(offline, "infer", lambda *a: pytest.fail("No silent CPU fallback"))
    (result,) = runner.execute(allocate(metal))
    assert result["status"] == "infrastructure_error"
    assert "MTL0" in result["grade"]["errors"][0] and result["metrics"]["model_calls"] == 0
    with pytest.raises(ValueError, match="local-device"):
        plan(parser().parse_args(["run", "--task", "signal", "--local-device", "metal"]))


@pytest.mark.parametrize("device", ["cpu", "metal"])
def test_device_flags_and_capture(checkout, monkeypatch, device):
    fake_machine(monkeypatch, "MTL0: Apple")
    matrix = local_plan("--local-device", device)
    (job,) = matrix["jobs"]
    monkeypatch.setattr(offline.shutil, "which", lambda binary: binary)
    monkeypatch.setattr(offline, "checked_weights", lambda c: checkout / "weights.gguf")

    def completion(args, seconds, *, cwd, env):
        assert args[args.index("-ngl") + 1] == ("99" if device == "metal" else "0")
        assert ("MTL0" in args) is (device == "metal")
        assert "--offline" in args and set(env) == {"HOME", "PATH", "TMPDIR"}
        return (
            0,
            b"return {}\n[end of text]",
            b"prompt eval time = 20 ms / 12 tokens\n eval time = 4 ms / 3 runs",
        )

    monkeypatch.setattr(offline, "limited", completion)
    assert offline.infer(job, "system", "prompt", 1, 1, Clock(10), checkout) == "return {}"
    request, response = lines(checkout / "calls.jsonl")
    assert ("MTL0" in request["args"]) is (device == "metal")
    assert response["input_tokens"] == 12 and response["output_tokens"] == 3
    assert response["possible_output_limit"] is False


@pytest.mark.parametrize("text", [b"", b"  [end of text]\n", b"```lua\n\n```\n"])
def test_empty_completion_is_not_a_valid_lua_delivery(checkout, monkeypatch, text):
    fake_machine(monkeypatch, "")
    (job,) = local_plan()["jobs"]
    monkeypatch.setattr(offline.shutil, "which", lambda binary: binary)
    monkeypatch.setattr(offline, "checked_weights", lambda c: checkout / "weights.gguf")
    monkeypatch.setattr(offline, "limited", lambda *a, **k: (0, text, b""))
    with pytest.raises(Halt, match="empty") as err:
        offline.infer(job, "system", "prompt", 1, 1, Clock(10), checkout)
    assert err.value.status == "generation_error"
    assert (checkout / "response.txt").read_bytes() == text
    assert lines(checkout / "calls.jsonl")[-1]["event"] == "response"


def test_output_limit_is_visible_and_unfinished_source_is_preserved(checkout, monkeypatch, capsys):
    fake_machine(monkeypatch, "")
    (job,) = local_plan()["jobs"]
    monkeypatch.setattr(offline.shutil, "which", lambda binary: binary)
    monkeypatch.setattr(offline, "checked_weights", lambda c: checkout / "weights.gguf")
    code = "```lua\nif color.r =="
    stats = b"common_perf_print:     eval time = 10 ms / 1399 runs"
    monkeypatch.setattr(offline, "limited", lambda *a, **k: (0, code.encode(), stats))
    assert offline.infer(job, "system", "prompt", 1, 1, Clock(10), checkout) == code
    assert "1400" in capsys.readouterr().out
    assert lines(checkout / "calls.jsonl")[-1]["possible_output_limit"] is True


def test_partial_local_output_is_only_failure_evidence(checkout, monkeypatch):
    fake_machine(monkeypatch, "")
    (job,) = local_plan()["jobs"]
    monkeypatch.setattr(offline.shutil, "which", lambda binary: binary)
    monkeypatch.setattr(offline, "checked_weights", lambda c: checkout / "weights.gguf")

    def timeout(*args, **kwargs):
        raise Halt("timeout", "Worker exceeded time limit") from subprocess.TimeoutExpired(
            "llama-completion", 10, output=b"local unfinished =\n"
        )

    monkeypatch.setattr(offline, "limited", timeout)
    with pytest.raises(Halt, match="generation") as error:
        offline.infer(job, "system", "prompt", 1, 1, Clock(10), checkout)
    assert error.value.status == "timeout"
    assert (checkout / "partial-response.txt").read_text() == "local unfinished =\n"
    assert not (checkout / "response.txt").exists()
    assert [r["event"] for r in lines(checkout / "calls.jsonl")] == ["request", "timeout"]
