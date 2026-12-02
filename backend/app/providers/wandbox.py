# ===== Yeh file kya karti hai =====
# Wandbox (wandbox.org) se code chalana: FREE, koi API key nahi, Docker nahi.
# Candidate ka code is server pe KABHI nahi chalta - Wandbox ke sandbox me chalta hai.
# Time limit hum khud lagate hain (CPU rlimit / Java watchdog), kyunki Wandbox me time-limit option nahi hai.

"""Wandbox client: a free public compile-and-run service (no key). Same result shape as judge0.run().

Notes
- Wandbox is a community service with no SLA. It sometimes answers "OCI runtime error ... Resource temporarily
  unavailable" when busy; those runs are retried with backoff.
- CPU time limits are enforced inside the program: RLIMIT_CPU for Python/C/C++, a CPU-time watchdog for Java.
- Code is sent to wandbox.org; nothing is saved there (no permalink is requested).
"""

import base64
import binascii
import math
import random
import re
import threading
import time

import httpx

from app.core.config import settings
from app.core.errors import AppError

# Fallback compiler names (used if /api/list.json can't be read). Newest versions are picked at runtime.
_FALLBACK = {"python": "cpython-3.14.10", "cpp": "gcc-13.2.0", "c": "gcc-13.2.0-c", "java": "openjdk-jdk-21+35"}
_compilers: dict[str, str] | None = None
_lock = threading.Lock()

_TLE_STATUSES = {137, 152}  # SIGKILL, SIGXCPU
_BUSY = "OCI runtime error"
_ATTEMPTS = 6


def _version_key(name: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", name))


# Wandbox ki compiler list se har language ka sabse naya stable compiler chuno.
def _pick(names: list[str]) -> dict[str, str]:
    def newest(cands):
        return max(cands, key=_version_key) if cands else None

    picked = {
        "python": newest([n for n in names if re.fullmatch(r"cpython-3\.\d+\.\d+", n)]),
        "cpp": newest([n for n in names if re.fullmatch(r"gcc-\d+\.\d+\.\d+", n)]),
        "c": newest([n for n in names if re.fullmatch(r"gcc-\d+\.\d+\.\d+-c", n)]),
        "java": newest([n for n in names if re.fullmatch(r"openjdk-jdk-\d+\+\d+", n)]),
    }
    return {k: v or _FALLBACK[k] for k, v in picked.items()}


def compilers() -> dict[str, str]:
    global _compilers
    with _lock:
        if _compilers is None:
            try:
                rows = httpx.get(f"{settings.wandbox_url.rstrip('/')}/api/list.json", timeout=20).json()
                _compilers = _pick([r["name"] for r in rows])
            except (httpx.HTTPError, ValueError, KeyError, TypeError):
                return dict(_FALLBACK)  # try the list again next time
        return _compilers


# ---------- per-language wrapping (adds the CPU limit without shifting the user's line numbers) ----------

_PY_RUNNER = (
    "import resource, runpy, sys\n"
    "resource.setrlimit(resource.RLIMIT_CPU, ({soft}, {hard}))\n"
    "sys.argv = ['solution.py']\n"
    "runpy.run_path('solution.py', run_name='__main__')\n"
)
_C_LIMIT = (
    "\n#include <sys/resource.h>\n"
    "__attribute__((constructor)) static void pf_cpu_limit(void)"
    "{{ struct rlimit r = {{ {soft}, {hard} }}; setrlimit(RLIMIT_CPU, &r); }}\n"
)
_JAVA_WATCHDOG = """
class PfWatchdog {{
    static void start() {{
        Thread t = new Thread(() -> {{
            java.lang.management.OperatingSystemMXBean os = java.lang.management.ManagementFactory.getOperatingSystemMXBean();
            while (true) {{
                long cpu = ((com.sun.management.OperatingSystemMXBean) os).getProcessCpuTime();
                if (cpu > {limit_ns}L) {{ System.out.flush(); Runtime.getRuntime().halt(152); }}
                try {{ Thread.sleep(50); }} catch (InterruptedException e) {{ return; }}
            }}
        }});
        t.setDaemon(true);
        t.start();
    }}
}}
"""


def _payload(language: str, source: str, stdin: str, time_limit: float) -> dict:
    soft = max(1, math.ceil(time_limit))
    body = {"compiler": compilers()[language], "stdin": stdin, "save": False}
    if language == "python":
        body["code"] = _PY_RUNNER.format(soft=soft, hard=soft + 1)
        body["codes"] = [{"file": "solution.py", "code": source}]
    elif language in ("c", "cpp"):
        body["code"] = source + _C_LIMIT.format(soft=soft, hard=soft + 1)
        body["compiler-option-raw"] = "-O2"
    else:  # java: file is prog.java, so Main must not be public; JVM gets 2x time + 1s for startup
        code = re.sub(r"\bpublic\s+((?:final\s+)?class\s+Main\b)", r"\1", source, count=1)
        code = re.sub(r"(class\s+Main\b[^{]*\{)", r"\1 static { PfWatchdog.start(); }", code, count=1)
        body["code"] = code + _JAVA_WATCHDOG.format(limit_ns=int((2 * time_limit + 1) * 1e9))
    return body


def _clean_python_traceback(text: str) -> str:
    """Hide the runner's own frames so the traceback starts at the candidate's solution.py."""
    lines = text.splitlines()
    if not lines or not lines[0].startswith("Traceback"):
        return text
    for i, line in enumerate(lines):
        if "solution.py" in line and "run_path" not in line:
            return "\n".join([lines[0], *lines[i:]])
    return text


# Code + input Wandbox ko bhejo aur result lao (judge0.run jaisa hi format).
def run(language: str, source: str, stdin: str, time_limit: float, memory_limit_kb: int) -> dict:
    data = _post(_payload(language, source, stdin, time_limit))
    return _single_result(language, data)


# Wandbox ko request bhejo; busy ho to thoda ruk ke dobara.
def _post(body: dict) -> dict:
    data = None
    # Busy replies come in short streaks: retry with backoff + jitter (about 25 s in total).
    for attempt in range(_ATTEMPTS):
        if attempt:
            time.sleep(min(8, 2 ** (attempt - 1)) + random.uniform(0, 1))
        try:
            response = httpx.post(f"{settings.wandbox_url.rstrip('/')}/api/compile.json", json=body, timeout=90)
        except httpx.HTTPError:
            continue
        if response.status_code >= 500 or response.status_code == 429:
            continue
        if response.status_code >= 400:
            raise AppError(502, "code_execution_failed", f"Wandbox returned HTTP {response.status_code}")
        data = response.json()
        if _BUSY in (data.get("program_error", "") + data.get("compiler_error", "")):
            data = None
            continue
        break
    if data is None:
        raise AppError(503, "code_execution_busy", "The free code runner (Wandbox) is busy right now. Please try again in a minute.")
    return data


def _single_result(language: str, data: dict) -> dict:
    status_code = int(data.get("status") or 0)
    signal = data.get("signal") or ""
    stdout = data.get("program_output") or ""
    stderr = data.get("program_error") or ""
    compile_output = data.get("compiler_error") or ""
    if language == "python":
        stderr = _clean_python_traceback(stderr)

    if status_code != 0 and compile_output and not stdout and not stderr:
        status = "compilation_error"
    elif language == "python" and status_code != 0 and "SyntaxError" in stderr:
        status, compile_output, stderr = "compilation_error", stderr, ""
    elif status_code in _TLE_STATUSES or signal in ("Killed", "CPU time limit exceeded"):
        status = "time_limit_exceeded"
    elif status_code != 0 or signal:
        status = "runtime_error"
    else:
        status = "accepted"
    return {
        "status_id": status_code,
        "status": status,
        "stdout": stdout,
        "stderr": stderr[:4000],
        "compile_output": compile_output[:4000] if status == "compilation_error" else "",
        "time": None,  # Wandbox does not report run time
        "memory": None,
    }


# =====================================================================================================
# Batch mode: ALL test cases in ONE Wandbox request (much faster, far fewer "busy" replies).
# A small harness runs the candidate's program once per test in a separate process (fresh state each
# time) with the CPU limit, and prints one line per test:  PFCASE <i> <exit|signal|tle> <code> <b64 out> <b64 err>
# Expected outputs are never sent to the sandbox; the API compares outputs itself.
# =====================================================================================================

_MAX_OUT = 1 << 20  # 1 MB per stream per test
# Wandbox returns at most ~128 KB of program output per request; frames are base64 (+33%), so one test's
# stdout can be about 90 KB. Callers size their batches with batch_cost() to stay under the cap.
RESPONSE_BUDGET = 100_000
REQUEST_BUDGET = 400_000  # bytes of test input per request (big hidden tests go in smaller batches)
_CUT_AT = 125_000  # a reply this long that ends mid-line was cut off by Wandbox
OUTPUT_LIMIT = 90_000


# A test's stdout over HASH_OVER bytes comes back as "#<hash>:<preview>": the FNV-1a 64 hash of the
# whitespace-normalised output (output_hash) plus the first PREVIEW bytes. The API hashes the expected output
# the same way, so long outputs never fill the reply and expected outputs still never reach the sandbox.
HASH_OVER = 8192
PREVIEW = 1024
_HASH_FMT = {"hash_over": HASH_OVER, "preview": PREVIEW}
_WS = b" \t\r\x0b\x0c"


def output_hash(text: str | bytes) -> str:
    raw = text.encode("utf-8") if isinstance(text, str) else text
    canon = b"\n".join(line.rstrip(_WS) for line in raw.split(b"\n")).strip(_WS + b"\n")
    h = 0xCBF29CE484222325
    for byte in canon:
        h = ((h ^ byte) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return f"{h:016x}"


def batch_cost(expected_output: str) -> int:
    """Approximate bytes one test's frame takes in the Wandbox reply (base64 stdout + frame header)."""
    size = len(expected_output.encode("utf-8"))
    return 4 * math.ceil((min(size, PREVIEW) if size > HASH_OVER else size + 1) / 3) + 60

_PY_HARNESS = '''import base64, resource, subprocess, sys
TL, WALL, STOP = {tl}, {wall}, {stop}
data = sys.stdin.buffer.read()
pos = data.index(b"\\n"); n = int(data[:pos]); pos += 1
cases = []
for _ in range(n):
    end = data.index(b"\\n", pos); size = int(data[pos:end]); pos = end + 1
    cases.append(data[pos:pos + size]); pos += size
def limit():
    resource.setrlimit(resource.RLIMIT_CPU, (TL, TL + 1))
def b64(b):
    return base64.b64encode(b[:{max_out}]).decode() or "-"
WS = b" \\t\\r\\x0b\\x0c"
def outfield(b):
    if len(b) <= {hash_over}:
        return b64(b)
    c = b"\\n".join(l.rstrip(WS) for l in b.split(b"\\n")).strip(WS + b"\\n")
    h = 0xcbf29ce484222325
    for x in c:
        h = ((h ^ x) * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return "#%016x:" % h + (base64.b64encode(b[:{preview}]).decode() or "-")
for i, inp in enumerate(cases):
    try:
        r = subprocess.run([sys.executable, "solution.py"], input=inp, capture_output=True, timeout=WALL, preexec_fn=limit)
        if r.returncode < 0:
            kind = "tle" if -r.returncode in (9, 24) else "signal"
            code = -r.returncode
        else:
            kind, code = "exit", r.returncode
        out, err = r.stdout, r.stderr
    except subprocess.TimeoutExpired as e:
        kind, code, out, err = "tle", 0, e.stdout or b"", e.stderr or b""
    print("PFCASE", i, kind, code, outfield(out), b64(err), flush=True)
    if STOP and (kind != "exit" or code != 0):
        break
'''

# Appended after the candidate's C/C++ code (their line numbers don't change). It runs as a startup constructor,
# BEFORE main: the parent forks one child per test and never reaches main itself; each child returns from the
# constructor and runs the candidate's real main (so `int main()` without `return 0;` keeps its normal meaning).
# Every identifier is pf_-prefixed so common contest macros (#define f first, #define int long long, ...) can't clash.
_C_HARNESS = '''
#undef int
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <signal.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <sys/resource.h>
static const char pf_b64t[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
static void pf_b64(const unsigned char *pf_s, size_t pf_n) {{
    size_t pf_i;
    if (pf_n == 0) {{ fputc('-', stdout); return; }}
    for (pf_i = 0; pf_i < pf_n; pf_i += 3) {{
        unsigned long pf_v = (unsigned long)pf_s[pf_i] << 16;
        if (pf_i + 1 < pf_n) pf_v |= (unsigned long)pf_s[pf_i + 1] << 8;
        if (pf_i + 2 < pf_n) pf_v |= pf_s[pf_i + 2];
        fputc(pf_b64t[(pf_v >> 18) & 63], stdout);
        fputc(pf_b64t[(pf_v >> 12) & 63], stdout);
        fputc(pf_i + 1 < pf_n ? pf_b64t[(pf_v >> 6) & 63] : '=', stdout);
        fputc(pf_i + 2 < pf_n ? pf_b64t[pf_v & 63] : '=', stdout);
    }}
}}
static int pf_ws(unsigned char pf_c) {{ return pf_c == ' ' || pf_c == '\\t' || pf_c == '\\r' || pf_c == 11 || pf_c == 12; }}
/* stdout over {hash_over} bytes: send "#<fnv1a64 of whitespace-normalised output>:<base64 preview>" instead */
static void pf_outfield(const unsigned char *pf_s, size_t pf_n) {{
    size_t pf_a = 0, pf_b = pf_n, pf_i, pf_ls, pf_le;
    unsigned long long pf_h = 0xcbf29ce484222325ULL;
    int pf_first = 1;
    if (pf_n <= {hash_over}) {{ pf_b64(pf_s, pf_n); return; }}
    while (pf_a < pf_b && (pf_ws(pf_s[pf_a]) || pf_s[pf_a] == '\\n')) pf_a++;
    while (pf_b > pf_a && (pf_ws(pf_s[pf_b - 1]) || pf_s[pf_b - 1] == '\\n')) pf_b--;
    pf_ls = pf_a;
    while (pf_ls <= pf_b) {{
        pf_le = pf_ls;
        while (pf_le < pf_b && pf_s[pf_le] != '\\n') pf_le++;
        pf_i = pf_le;
        while (pf_i > pf_ls && pf_ws(pf_s[pf_i - 1])) pf_i--;
        if (!pf_first) {{ pf_h ^= (unsigned char)'\\n'; pf_h *= 0x100000001b3ULL; }}
        pf_first = 0;
        for (; pf_ls < pf_i; pf_ls++) {{ pf_h ^= pf_s[pf_ls]; pf_h *= 0x100000001b3ULL; }}
        if (pf_le >= pf_b) break;
        pf_ls = pf_le + 1;
    }}
    printf("#%016llx:", pf_h);
    pf_b64(pf_s, pf_n < {preview} ? pf_n : {preview});
}}
static unsigned char *pf_slurp_fd(int pf_fd, size_t *pf_len) {{
    size_t pf_cap = 65536, pf_got = 0;
    long pf_k;
    unsigned char *pf_buf = (unsigned char *)malloc(pf_cap + 1);
    while ((pf_k = (long)read(pf_fd, pf_buf + pf_got, pf_cap - pf_got)) > 0) {{
        pf_got += (size_t)pf_k;
        if (pf_got == pf_cap) {{ pf_cap *= 2; pf_buf = (unsigned char *)realloc(pf_buf, pf_cap + 1); }}
    }}
    pf_buf[pf_got] = 0;
    *pf_len = pf_got;
    return pf_buf;
}}
static unsigned char *pf_slurp(const char *pf_path, size_t *pf_len) {{
    unsigned char *pf_buf;
    int pf_fd = open(pf_path, O_RDONLY);
    if (pf_fd < 0) {{ *pf_len = 0; pf_buf = (unsigned char *)malloc(1); pf_buf[0] = 0; return pf_buf; }}
    pf_buf = pf_slurp_fd(pf_fd, pf_len);
    close(pf_fd);
    return pf_buf;
}}
__attribute__((constructor(101))) static void pf_harness(void) {{
    size_t pf_total, pf_pos = 0, pf_ol, pf_el;
    unsigned char *pf_all = pf_slurp_fd(0, &pf_total), *pf_o, *pf_e;
    char *pf_end;
    long pf_n = strtol((char *)pf_all, &pf_end, 10), pf_i, pf_size;
    pf_pos = (size_t)(pf_end - (char *)pf_all) + 1;
    for (pf_i = 0; pf_i < pf_n; pf_i++) {{
        int pf_st, pf_code;
        const char *pf_kind;
        pid_t pf_pid;
        FILE *pf_f;
        pf_size = strtol((char *)pf_all + pf_pos, &pf_end, 10);
        pf_pos = (size_t)(pf_end - (char *)pf_all) + 1;
        pf_f = fopen("pf_in.txt", "wb");
        fwrite(pf_all + pf_pos, 1, (size_t)pf_size, pf_f);
        fclose(pf_f);
        pf_pos += (size_t)pf_size;
        fflush(stdout);
        pf_pid = fork();
        if (pf_pid == 0) {{
            struct rlimit pf_r;
            int pf_fi = open("pf_in.txt", O_RDONLY);
            int pf_fo = open("pf_out.txt", O_WRONLY | O_CREAT | O_TRUNC, 0600);
            int pf_fe = open("pf_err.txt", O_WRONLY | O_CREAT | O_TRUNC, 0600);
            dup2(pf_fi, 0); dup2(pf_fo, 1); dup2(pf_fe, 2);
            close(pf_fi); close(pf_fo); close(pf_fe);
            pf_r.rlim_cur = {tl}; pf_r.rlim_max = {tl} + 1;
            setrlimit(RLIMIT_CPU, &pf_r);
            alarm({wall});
            return; /* child: continue into the candidate's main() */
        }}
        waitpid(pf_pid, &pf_st, 0);
        if (WIFSIGNALED(pf_st)) {{
            pf_code = WTERMSIG(pf_st);
            pf_kind = (pf_code == SIGXCPU || pf_code == SIGKILL || pf_code == SIGALRM) ? "tle" : "signal";
        }} else {{
            pf_kind = "exit";
            pf_code = WEXITSTATUS(pf_st);
        }}
        pf_o = pf_slurp("pf_out.txt", &pf_ol);
        pf_e = pf_slurp("pf_err.txt", &pf_el);
        if (pf_el > {max_out}) pf_el = {max_out};
        printf("PFCASE %ld %s %d ", pf_i, pf_kind, pf_code);
        pf_outfield(pf_o, pf_ol);
        fputc(' ', stdout);
        pf_b64(pf_e, pf_el);
        fputc('\\n', stdout);
        fflush(stdout);
        free(pf_o);
        free(pf_e);
        if ({stop} && (strcmp(pf_kind, "exit") != 0 || pf_code != 0)) break;
    }}
    fflush(stdout);
    _exit(0); /* parent never runs the candidate's main */
}}
'''

# The candidate's class Main is renamed PfUserMain; this harness becomes Main and starts one JVM per test.
_JAVA_HARNESS = '''
class Main {{
    public static void main(String[] pfArgs) throws Exception {{
        byte[] all = System.in.readAllBytes();
        int pos = 0;
        int nl = indexOf(all, pos);
        int n = Integer.parseInt(new String(all, pos, nl - pos).trim());
        pos = nl + 1;
        String javaBin = System.getProperty("java.home") + "/bin/java";
        String cp = System.getProperty("java.class.path");
        java.util.Base64.Encoder enc = java.util.Base64.getEncoder();
        for (int i = 0; i < n; i++) {{
            nl = indexOf(all, pos);
            int size = Integer.parseInt(new String(all, pos, nl - pos).trim());
            pos = nl + 1;
            java.nio.file.Files.write(java.nio.file.Paths.get("pf_in.txt"), java.util.Arrays.copyOfRange(all, pos, pos + size));
            pos += size;
            ProcessBuilder pb = new ProcessBuilder(javaBin, "-Xss64m", "-Xmx256m", "-XX:+UseSerialGC", "-cp", cp, "PfUserMain");
            pb.redirectInput(new java.io.File("pf_in.txt"));
            pb.redirectOutput(new java.io.File("pf_out.txt"));
            pb.redirectError(new java.io.File("pf_err.txt"));
            Process p = pb.start();
            String kind;
            int code;
            if (!p.waitFor({wall_ms}L, java.util.concurrent.TimeUnit.MILLISECONDS)) {{
                p.destroyForcibly();
                p.waitFor();
                kind = "tle";
                code = 0;
            }} else {{
                code = p.exitValue();
                kind = code > 128 ? "signal" : "exit";
            }}
            System.out.println("PFCASE " + i + " " + kind + " " + code + " " + outField(enc, "pf_out.txt") + " " + b64(enc, "pf_err.txt"));
            System.out.flush();
            if ({stop} && (!kind.equals("exit") || code != 0)) break;
        }}
    }}
    static int indexOf(byte[] a, int from) {{
        for (int i = from; i < a.length; i++) if (a[i] == '\\n') return i;
        return a.length;
    }}
    static boolean ws(int c) {{ return c == ' ' || c == '\\t' || c == '\\r' || c == 11 || c == 12; }}
    static String outField(java.util.Base64.Encoder enc, String path) throws Exception {{
        byte[] s = java.nio.file.Files.readAllBytes(java.nio.file.Paths.get(path));
        if (s.length <= {hash_over}) return b64(enc, path);
        int a = 0, b = s.length;
        while (a < b && (ws(s[a] & 255) || s[a] == '\\n')) a++;
        while (b > a && (ws(s[b - 1] & 255) || s[b - 1] == '\\n')) b--;
        long h = 0xcbf29ce484222325L;
        boolean first = true;
        int ls = a;
        while (ls <= b) {{
            int le = ls;
            while (le < b && s[le] != '\\n') le++;
            int e = le;
            while (e > ls && ws(s[e - 1] & 255)) e--;
            if (!first) {{ h ^= '\\n'; h *= 0x100000001b3L; }}
            first = false;
            for (int k = ls; k < e; k++) {{ h ^= (s[k] & 255); h *= 0x100000001b3L; }}
            if (le >= b) break;
            ls = le + 1;
        }}
        String preview = enc.encodeToString(java.util.Arrays.copyOf(s, Math.min(s.length, {preview})));
        return "#" + String.format("%016x", h) + ":" + (preview.isEmpty() ? "-" : preview);
    }}
    static String b64(java.util.Base64.Encoder enc, String path) throws Exception {{
        byte[] b = java.nio.file.Files.readAllBytes(java.nio.file.Paths.get(path));
        if (b.length > {max_out}) b = java.util.Arrays.copyOf(b, {max_out});
        String s = enc.encodeToString(b);
        return s.isEmpty() ? "-" : s;
    }}
}}
'''


def _frame_inputs(inputs: list[str]) -> str:
    parts = [f"{len(inputs)}\n"]
    for text in inputs:
        raw = text.encode("utf-8")
        parts.append(f"{len(raw)}\n")
        parts.append(text)
    return "".join(parts)


def _batch_payload(language: str, source: str, inputs: list[str], time_limit: float, stop: bool) -> dict:
    tl = max(1, math.ceil(time_limit))
    body = {"compiler": compilers()[language], "stdin": _frame_inputs(inputs), "save": False}
    if language == "python":
        body["code"] = _PY_HARNESS.format(tl=tl, wall=3 * tl + 2, stop=stop, max_out=_MAX_OUT, **_HASH_FMT)
        body["codes"] = [{"file": "solution.py", "code": source}]
    elif language in ("c", "cpp"):
        body["code"] = source + "\n" + _C_HARNESS.format(tl=tl, wall=3 * tl + 2, stop=int(stop), max_out=_MAX_OUT, **_HASH_FMT)
        body["compiler-option-raw"] = "-O2"
    else:
        code = re.sub(r"\bMain\b", "PfUserMain", source)
        code = re.sub(r"(?m)^(\s*)public\s+((?:final\s+|abstract\s+)?(?:class|interface|enum|record)\b)", r"\1\2", code)
        wall_ms = int((2 * time_limit + 2) * 1000)
        body["code"] = code + _JAVA_HARNESS.format(wall_ms=wall_ms, stop=str(stop).lower(), max_out=_MAX_OUT, **_HASH_FMT)
    return body


def _parse_frames(text: str) -> dict[int, tuple[str, int, str, str]]:
    frames = {}
    for line in text.splitlines():
        parts = line.split(" ")
        if len(parts) != 6 or parts[0] != "PFCASE":
            continue
        try:
            _, idx, kind, code, out, err = parts
            dec = lambda s: "" if s == "-" else base64.b64decode(s, validate=True).decode("utf-8", errors="replace")
            out_hash = None
            if out.startswith("#"):  # long stdout: "#<16 hex hash>:<base64 preview>"
                out_hash, out = out[1:17], out[18:]
                int(out_hash, 16)
            frames[int(idx)] = (kind, int(code), dec(out), dec(err), out_hash)
        except (ValueError, binascii.Error):
            continue
    return frames


_SIGNALS = {6: "Aborted (SIGABRT)", 8: "Floating point exception (SIGFPE), e.g. division by zero",
            11: "Segmentation fault (SIGSEGV): invalid memory access or stack overflow"}


def _frame_result(language: str, kind: str, code: int, out: str, err: str, out_hash: str | None = None) -> dict:
    err = err.replace("/home/wandbox/", "")
    if language == "java":
        err = err.replace("PfUserMain", "Main")
    if kind == "signal" and not err.strip():
        err = _SIGNALS.get(code, f"Program killed by signal {code}")
    compile_output = ""
    if kind == "tle":
        status = "time_limit_exceeded"
    elif kind == "signal" or code != 0:
        status = "runtime_error"
        if language == "python" and "SyntaxError" in err:
            status, compile_output, err = "compilation_error", err, ""
    else:
        status = "accepted"
    result = {"status_id": code, "status": status, "stdout": out, "stderr": err[:4000],
              "compile_output": compile_output[:4000], "time": None, "memory": None}
    if out_hash:
        result["stdout_hash"] = out_hash  # stdout holds only the first PREVIEW bytes
    return result


# Saare tests ek hi Wandbox request me. Result list: har test ka dict, ya None agar woh chala hi nahi
# (stop=True pe pehle fail ke baad ke tests).
def run_batch(language: str, source: str, inputs: list[str], time_limit: float, stop: bool) -> list[dict | None]:
    data = _post(_batch_payload(language, source, inputs, time_limit, stop))
    compile_error = (data.get("compiler_error") or "").replace("PfUserMain", "Main")
    output = data.get("program_output") or ""
    # Wandbox cuts program_output at ~128 KB, usually mid-frame. Drop that partial last frame: those tests did
    # not fail, their results just did not fit (they are re-run below).
    last = output.rsplit("\n", 1)[-1]
    truncated = bool(last) and (len(output) >= _CUT_AT or not _parse_frames(last))
    if truncated:
        output = output[: len(output) - len(last)]
    frames = _parse_frames(output)

    if not frames and int(data.get("status") or 0) != 0 and compile_error:
        result = {"status_id": int(data["status"]), "status": "compilation_error", "stdout": "", "stderr": "",
                  "compile_output": compile_error[:4000], "time": None, "memory": None}
        return [result] + [None] * (len(inputs) - 1)

    results: list[dict | None] = []
    for i in range(len(inputs)):
        if i in frames:
            results.append(_frame_result(language, *frames[i]))
            continue
        earlier_failed = any(r is not None and r["status"] != "accepted" for r in results)
        if stop and earlier_failed:
            results.append(None)  # skipped after a failure
        elif truncated and i > 0:
            # run the remaining tests in a fresh request (each request returns at least one more test)
            results.extend(run_batch(language, source, inputs[i:], time_limit, stop))
            break
        elif truncated:
            results.append({"status_id": 0, "status": "runtime_error", "stdout": "",
                            "stderr": f"Output too large: the sandbox returns at most about {OUTPUT_LIMIT // 1024} KB "
                                      "per test.", "compile_output": "", "time": None, "memory": None})
            results.extend([None] * (len(inputs) - 1))
            break
        else:
            # the whole run was cut short (Wandbox's own limit): count the first missing test as too slow
            results.append({"status_id": int(data.get("status") or 0), "status": "time_limit_exceeded", "stdout": "",
                            "stderr": "", "compile_output": "", "time": None, "memory": None})
            results.extend([None] * (len(inputs) - i - 1))
            break
    return results
