# Wandbox (free code runner): request shape, CPU limits, status mapping, retries. No network calls.

import httpx

from app.core.config import settings
from app.providers import judge0, wandbox


def _fake_wandbox(monkeypatch, replies):
    """replies: JSON dicts returned in order (the last one repeats); returns the list of sent request bodies."""
    sent = []
    monkeypatch.setattr(wandbox, "_compilers", dict(wandbox._FALLBACK))
    monkeypatch.setattr(wandbox.time, "sleep", lambda s: None)

    def fake_post(url, json, timeout):
        sent.append(json)
        return httpx.Response(200, json=replies[min(len(sent), len(replies)) - 1], request=httpx.Request("POST", url))

    monkeypatch.setattr(wandbox.httpx, "post", fake_post)
    return sent


def test_wandbox_is_used_when_selected(monkeypatch):
    monkeypatch.setattr(settings, "code_runner", "wandbox")
    sent = _fake_wandbox(monkeypatch, [{"status": "0", "program_output": "42\n"}])
    assert judge0.available() and judge0.provider_name() == "wandbox"
    r = judge0.run("cpp", "int main(){}", "1 2\n", 2.0, 128000)
    assert r["status"] == "accepted" and r["stdout"] == "42\n"
    body = sent[0]
    assert body["stdin"] == "1 2\n" and body["compiler"] == "gcc-13.2.0" and body["save"] is False
    # CPU limit is appended after the user's code, so their line numbers don't change
    assert body["code"].startswith("int main(){}") and "RLIMIT_CPU" in body["code"]


def test_wandbox_python_runs_solution_file_with_cpu_limit(monkeypatch):
    sent = _fake_wandbox(monkeypatch, [{"status": "0", "program_output": "ok\n"}])
    wandbox.run("python", "print('ok')", "", 3.0, 128000)
    assert sent[0]["codes"] == [{"file": "solution.py", "code": "print('ok')"}]
    assert "RLIMIT_CPU, (3, 4)" in sent[0]["code"]


def test_wandbox_java_main_made_non_public_and_watched(monkeypatch):
    sent = _fake_wandbox(monkeypatch, [{"status": "0", "program_output": "1\n"}])
    wandbox.run("java", "public class Main {\n  public static void main(String[] a){}\n}", "", 2.0, 128000)
    code = sent[0]["code"]
    assert "public class Main" not in code
    assert code.startswith("class Main { static { PfWatchdog.start(); }")
    assert "class PfWatchdog" in code


def test_wandbox_status_mapping(monkeypatch):
    traceback = (
        "Traceback (most recent call last):\n"
        '  File "/home/wandbox/prog.py", line 4, in <module>\n'
        "    runpy.run_path('solution.py', run_name='__main__')\n"
        '  File "solution.py", line 2, in <module>\n'
        "ZeroDivisionError: division by zero"
    )
    cases = [
        ("cpp", {"status": "1", "compiler_error": "prog.cc:1: error: x"}, "compilation_error"),
        ("cpp", {"status": "137"}, "time_limit_exceeded"),
        ("python", {"status": "152"}, "time_limit_exceeded"),
        ("cpp", {"status": "139", "signal": "Segmentation fault"}, "runtime_error"),
        ("python", {"status": "1", "program_error": traceback}, "runtime_error"),
        ("python", {"status": "1", "program_error": '  File "solution.py", line 1\nSyntaxError: bad'}, "compilation_error"),
        ("java", {"status": "0", "program_output": "5\n", "compiler_error": "Note: some warning"}, "accepted"),
    ]
    for language, reply, expected in cases:
        _fake_wandbox(monkeypatch, [reply])
        r = wandbox.run(language, "x", "", 2.0, 128000)
        assert r["status"] == expected, (reply, r)
    _fake_wandbox(monkeypatch, [{"status": "1", "program_error": traceback}])
    stderr = wandbox.run("python", "x", "", 2.0, 128000)["stderr"]
    assert stderr.startswith("Traceback") and "prog.py" not in stderr and "ZeroDivisionError" in stderr


def test_wandbox_retries_when_busy_then_gives_clear_error(monkeypatch):
    busy = {"status": "126", "program_error": "Error: OCI runtime error: crun: clone: Resource temporarily unavailable"}
    sent = _fake_wandbox(monkeypatch, [busy, {"status": "0", "program_output": "ok"}])
    assert wandbox.run("cpp", "x", "", 2.0, 128000)["status"] == "accepted" and len(sent) == 2

    sent = _fake_wandbox(monkeypatch, [busy])
    try:
        wandbox.run("cpp", "x", "", 2.0, 128000)
    except Exception as exc:  # AppError
        assert exc.code == "code_execution_busy" and len(sent) == wandbox._ATTEMPTS
    else:
        raise AssertionError("expected a busy error")


def test_wandbox_picks_newest_stable_compilers():
    names = ["cpython-head", "cpython-3.12.16", "cpython-3.14.10", "cpython-2.7-head", "gcc-head", "gcc-12.3.0",
             "gcc-13.2.0", "gcc-13.2.0-c", "gcc-9.3.0-c", "openjdk-jdk-21+35", "openjdk-jdk-22+36"]
    assert wandbox._pick(names) == {
        "python": "cpython-3.14.10", "cpp": "gcc-13.2.0", "c": "gcc-13.2.0-c", "java": "openjdk-jdk-22+36",
    }
