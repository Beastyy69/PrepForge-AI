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


def test_submit_through_api_batches_wandbox_requests(client, candidate, monkeypatch):
    monkeypatch.setattr(settings, "code_runner", "wandbox")
    detail = client.get("/coding/problems/valid-anagram", headers=candidate).json()
    assert len(detail["sample_tests"]) + detail["hidden_test_count"] == 106

    # a correct "program": the fake sandbox answers every case with the right verdict
    def fake_batch(language, source, inputs, time_limit, stop):
        def ok(t):
            a, b = t.split()
            return "true" if sorted(a) == sorted(b) else "false"
        return [{"status_id": 0, "status": "accepted", "stdout": ok(t), "stderr": "", "compile_output": "",
                 "time": None, "memory": None} for t in inputs]

    calls = []
    monkeypatch.setattr(wandbox, "run_batch", lambda *a: calls.append(a) or fake_batch(*a))
    r = client.post("/coding/problems/valid-anagram/submit", json={"language": "python", "source_code": "..."},
                    headers=candidate).json()
    assert r["status"] == "accepted" and r["passed"] == r["total"] == 106
    # 106 tests go in chunks (size limited by WANDBOX_CHUNK and payload size), every test sent once, stop on fail
    assert len(calls) >= 4 and sum(len(c[2]) for c in calls) == 106 and all(c[4] is True for c in calls)
    assert judge0.provider_name() == "wandbox"


def _fake_seq(monkeypatch, replies):
    sent = []
    monkeypatch.setattr(wandbox, "_compilers", dict(wandbox._FALLBACK))
    monkeypatch.setattr(wandbox.time, "sleep", lambda s: None)

    def fake_post(url, json, timeout):
        sent.append(json)
        return httpx.Response(200, json=replies[len(sent) - 1], request=httpx.Request("POST", url))

    monkeypatch.setattr(wandbox.httpx, "post", fake_post)
    return sent


def test_cut_off_reply_reruns_the_missing_tests(monkeypatch):
    # Wandbox cut the reply mid-frame (~128 KB cap): tests 2-3 did not fail, they are run again
    first = "\n".join([_frame(0, "exit", 0, "a"), _frame(1, "exit", 0, "b"), "PFCASE 2 exit 0 Yw"])
    second = "\n".join([_frame(0, "exit", 0, "c"), _frame(1, "exit", 0, "d")]) + "\n"
    sent = _fake_seq(monkeypatch, [{"status": "0", "program_output": first},
                                   {"status": "0", "program_output": second}])
    r = wandbox.run_batch("python", "x", ["1", "2", "3", "4"], 2.0, True)
    assert [x["stdout"] for x in r] == ["a", "b", "c", "d"] and all(x["status"] == "accepted" for x in r)
    assert len(sent) == 2 and sent[1]["stdin"].startswith("2\n")  # only the two missing tests re-sent


def test_single_test_output_over_the_cap_is_reported(monkeypatch):
    _fake_seq(monkeypatch, [{"status": "0", "program_output": "PFCASE 0 exit 0 " + "QUJD" * 32000}])
    r = wandbox.run_batch("python", "x", ["1", "2"], 2.0, True)
    assert r[0]["status"] == "runtime_error" and "Output too large" in r[0]["stderr"] and r[1] is None


def test_chunks_follow_expected_output_size():
    small = judge0._wandbox_chunks(["x"] * 60, ["1"] * 60)
    assert [len(c) for c in small] == [26, 26, 8]
    mid = judge0._wandbox_chunks(["x"] * 20, ["9" * 8_000] * 20)  # sent in full: ~10.7 KB of base64 each
    assert [len(c) for c in mid] == [9, 9, 2]
    big = judge0._wandbox_chunks(["x"] * 30, ["9" * 40_000] * 30)  # over HASH_OVER: only hash + 1 KB preview
    assert [len(c) for c in big] == [26, 4]


def test_long_stdout_comes_back_as_hash_and_is_compared_by_hash():
    expected = "\n".join(str(i) for i in range(5000))
    printed = "\n" + "\n".join(f"{i}  \t" for i in range(5000)) + "\n\n"  # extra whitespace is ignored
    h = wandbox.output_hash(printed)
    assert h == wandbox.output_hash(expected) and h != wandbox.output_hash(expected + "1")
    frames = wandbox._parse_frames(f"PFCASE 0 exit 0 #{h}:{_b64(printed[:1024])} -\n")
    r = wandbox._frame_result("python", *frames[0])
    assert r["stdout_hash"] == h and r["stdout"] == printed[:1024]
    assert judge0.output_matches(r, expected) and not judge0.output_matches(r, expected + "1")
    assert judge0.output_matches({"stdout": " 1 \n2\n\n"}, "1\n2")  # short outputs: normal comparison


def test_harnesses_hash_long_output_in_every_language():
    for language, source in (("python", "x"), ("cpp", "int main(){}"), ("c", "int main(){}"),
                             ("java", "public class Main {}")):
        code = wandbox._batch_payload(language, source, ["1"], 2.0, True)["code"]
        assert str(wandbox.HASH_OVER) in code and "cbf29ce484222325" in code.lower(), language


def test_wrong_first_chunk_stops_after_one_request(monkeypatch):
    monkeypatch.setattr(settings, "code_runner", "wandbox")
    calls = []

    def fake_batch(language, source, inputs, time_limit, stop):
        calls.append(len(inputs))
        return [{"status_id": 0, "status": "accepted", "stdout": "wrong", "stderr": "", "compile_output": "",
                 "time": None, "memory": None} for _ in inputs]

    monkeypatch.setattr(wandbox, "run_batch", fake_batch)
    r = judge0.run_many("python", "x", ["i"] * 100, 2.0, 128000, stop=True, expected=["right"] * 100)
    assert calls == [26] and len(r) == 100 and r[26:] == [None] * 74
