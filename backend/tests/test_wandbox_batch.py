# Wandbox batch mode: every test case in ONE request through a small per-language harness. No network calls.

import base64

import httpx

from app.core.config import settings
from app.providers import judge0, wandbox


def _b64(s: str) -> str:
    return base64.b64encode(s.encode()).decode() or "-"


def _frame(i, kind, code, out="", err=""):
    return f"PFCASE {i} {kind} {code} {_b64(out) if out else '-'} {_b64(err) if err else '-'}"


def _fake(monkeypatch, reply):
    sent = []
    monkeypatch.setattr(wandbox, "_compilers", dict(wandbox._FALLBACK))
    monkeypatch.setattr(wandbox.time, "sleep", lambda s: None)

    def fake_post(url, json, timeout):
        sent.append(json)
        return httpx.Response(200, json=reply, request=httpx.Request("POST", url))

    monkeypatch.setattr(wandbox.httpx, "post", fake_post)
    return sent


def test_inputs_are_length_framed():
    framed = wandbox._frame_inputs(["1 2\n", "héllo\n", ""])
    assert framed == "3\n4\n1 2\n7\nhéllo\n0\n"  # lengths are UTF-8 byte counts


def test_c_harness_runs_before_main_and_keeps_user_lines(monkeypatch):
    sent = _fake(monkeypatch, {"status": "0", "program_output": _frame(0, "exit", 0, "3\n")})
    wandbox.run_batch("cpp", "int main(){}", ["1 2\n"], 2.0, True)
    body = sent[0]
    assert body["code"].startswith("int main(){}\n")  # candidate code first, untouched
    assert "__attribute__((constructor(101)))" in body["code"] and "-Dmain" not in body.get("compiler-option-raw", "")
    assert body["stdin"] == "1\n4\n1 2\n"


def test_java_main_renamed_and_harness_added(monkeypatch):
    sent = _fake(monkeypatch, {"status": "0", "program_output": _frame(0, "exit", 0, "1\n")})
    src = "import java.util.*;\npublic class Main {\n  static Main self;\n  public static void main(String[] a){}\n}"
    wandbox.run_batch("java", src, ["x\n"], 2.0, True)
    code = sent[0]["code"]
    assert "class PfUserMain {" in code and "static PfUserMain self;" in code and "public class" not in code
    assert '"PfUserMain");' in code and "\nclass Main {" in code


def test_python_harness_gets_solution_file(monkeypatch):
    sent = _fake(monkeypatch, {"status": "0", "program_output": _frame(0, "exit", 0, "ok\n")})
    wandbox.run_batch("python", "print('ok')", ["\n"], 3.0, False)
    assert sent[0]["codes"] == [{"file": "solution.py", "code": "print('ok')"}]
    assert "TL, WALL, STOP = 3, 11, False" in sent[0]["code"]


def test_frames_map_to_results(monkeypatch):
    output = "\n".join([
        _frame(0, "exit", 0, "42\n"),
        _frame(1, "exit", 1, "", 'Traceback...\n  File "/home/wandbox/solution.py", line 1\nZeroDivisionError'),
        _frame(2, "tle", 24),
        _frame(3, "signal", 11),
    ])
    _fake(monkeypatch, {"status": "0", "program_output": output})
    r = wandbox.run_batch("python", "x", ["a", "b", "c", "d"], 2.0, False)
    assert [x["status"] for x in r] == ["accepted", "runtime_error", "time_limit_exceeded", "runtime_error"]
    assert r[0]["stdout"] == "42\n"
    assert "/home/wandbox/" not in r[1]["stderr"] and 'File "solution.py"' in r[1]["stderr"]
    assert "Segmentation fault" in r[3]["stderr"]


def test_stop_marks_later_tests_not_run(monkeypatch):
    _fake(monkeypatch, {"status": "0", "program_output": "\n".join([_frame(0, "exit", 0, "1"), _frame(1, "tle", 9)])})
    r = wandbox.run_batch("cpp", "x", ["a", "b", "c"], 2.0, True)
    assert [x and x["status"] for x in r] == ["accepted", "time_limit_exceeded", None]


def test_cut_short_run_counts_as_too_slow(monkeypatch):
    _fake(monkeypatch, {"status": "137", "program_output": _frame(0, "exit", 0, "1")})
    r = wandbox.run_batch("cpp", "x", ["a", "b", "c"], 2.0, False)
    assert [x and x["status"] for x in r] == ["accepted", "time_limit_exceeded", None]


def test_compile_error_reported_once(monkeypatch):
    _fake(monkeypatch, {"status": "1", "compiler_error": "prog.java:3: error: cannot find symbol PfUserMain"})
    r = wandbox.run_batch("java", "x", ["a", "b"], 2.0, True)
    assert r[0]["status"] == "compilation_error" and r[1] is None
    assert "PfUserMain" not in r[0]["compile_output"] and "Main" in r[0]["compile_output"]


def test_submit_through_api_uses_one_wandbox_request(client, candidate, monkeypatch):
    monkeypatch.setattr(settings, "code_runner", "wandbox")
    detail = client.get("/coding/problems/count-vowels", headers=candidate).json()
    assert len(detail["sample_tests"]) + detail["hidden_test_count"] == 5

    # a correct "program": the fake sandbox answers every case with the right vowel count
    def fake_batch(language, source, inputs, time_limit, stop):
        return [{"status_id": 0, "status": "accepted", "stdout": str(sum(t.lower().count(v) for v in "aeiou")),
                 "stderr": "", "compile_output": "", "time": None, "memory": None} for t in inputs]

    calls = []
    monkeypatch.setattr(wandbox, "run_batch", lambda *a: calls.append(a) or fake_batch(*a))
    r = client.post("/coding/problems/count-vowels/submit", json={"language": "python", "source_code": "..."},
                    headers=candidate).json()
    assert r["status"] == "accepted" and r["passed"] == r["total"] == 5
    assert len(calls) == 1 and len(calls[0][2]) == 5 and calls[0][4] is True  # one request, all tests, stop on fail
    assert judge0.provider_name() == "wandbox"
