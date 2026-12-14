"""Check a ccb3sum implementation against the BLAKE3 coding challenge, one step at a time.

Run from the blake3 folder:

    python tools/check.py 1              step 1 only, against the C# build
    python tools/check.py 1 2 3          several steps
    python tools/check.py all            steps 1 to 10
    python tools/check.py 6 --big        step 6 with the challenge's full 2 GB file
    python tools/check.py all -- <cmd>   check any other implementation: put its command after --
                                         e.g.  -- python python/ccb3sum.py
                                               -- go/ccb3sum.exe     (after: go build -o go/ccb3sum.exe ./go)

With no command after --, it runs the newest C# build it finds at csharp/bin/*/net*/ccb3sum(.exe),
so run `dotnet build csharp` first.

Expected answers come from the official BLAKE3 test vectors (tools/test_vectors.json) and from the
challenge text. Test inputs are generated into .inputs/ (gitignored) and reused between runs.
Standard library only. Exit code is 0 when every test passes.
"""

import glob
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # the blake3 folder
INPUTS = os.path.join(ROOT, ".inputs")

with open(os.path.join(HERE, "test_vectors.json"), encoding="utf-8") as _f:
    VECTORS = json.load(_f)
CASES = {c["input_len"]: c for c in VECTORS["cases"]}
KEY = VECTORS["key"].encode("ascii")          # "whats the Elvish word for friend"
CONTEXT = VECTORS["context_string"]           # "BLAKE3 2019-12-27 16:29:52 test vectors context"

# Answers the official vectors don't cover. The first two are quoted in the challenge; the rest were
# computed with the official blake3 library. All were cross-checked against that library on 2026-12-13.
HASH_A = "17762fddd969a453925d65717ac3eea21320b66b54342fde15128d6caf21215f"
HASH_HELLO_WORLD = "d74981efa70a0c880b8d8c1985d075dbcbf679b99a5f9914e5aaf96b831a9e24"
ZEROS_HASH = {
    268_435_456: "9216a60cba88b32b18349b83c57c22d2e3b514a9720916952e214e5fc065c538",    # 256 MiB of zeros
    2_000_000_000: "e7fc421dc1e8edf648ce9f3c2e467beb6e8bfef47723c09e1121e47517a999ad",  # the challenge's big file
}
ODD_PATTERN_LEN = 67_121_209  # 64 MiB + 12,345 bytes: a chunk count that isn't a power of two
ODD_PATTERN_HASH = "ae40f6a6df7343293078b5cb28b64eadc92412afddd9e7a8fb5f35fbf6ebfd7b"

TITLES = {
    1: "Compression function: inputs up to 64 bytes",
    2: "One chunk: inputs up to 1024 bytes",
    3: "The tree: inputs of any length",
    4: "Extended output: -l / --length",
    5: "File names, stdin and --no-names",
    6: "Errors and big files",
    7: "Keyed hashing: --keyed",
    8: "Key derivation: --derive-key",
    9: "All official test vectors (131-byte output, all 3 modes)",
    10: "Stretch: parallel hashing with --num-threads",
}

CMD = []          # the implementation's command line, filled in by main()
BIG = False       # --big: use the 2 GB file in step 6
passed = 0
failed = 0
warnings = 0


# ---------------------------------------------------------------- inputs

def make_input(n):
    """The test pattern: 0, 1, 2, ..., 250, 0, 1, ... (same as tools/make_input.py)."""
    return bytes(i % 251 for i in range(n))


def h(n, mode="hash", nbytes=32):
    """Expected hex for an n-byte pattern input, from the official vectors (131 bytes max)."""
    return CASES[n][mode][: nbytes * 2]


def _ensure(name, size, unit):
    path = os.path.join(INPUTS, name)
    if not (os.path.exists(path) and os.path.getsize(path) == size):
        os.makedirs(INPUTS, exist_ok=True)
        if size >= 10_000_000:
            print(f"        (creating {name}, {size:,} bytes, once)")
        view = memoryview(unit)
        with open(path + ".tmp", "wb") as f:
            left = size
            while left:
                k = min(left, len(unit))
                f.write(view[:k])
                left -= k
        os.replace(path + ".tmp", path)
    return name


def pattern_file(n):
    # The unit is a whole number of 251-byte repeats, so writing it back to back keeps the pattern going.
    return _ensure(f"input_{n}.bin", n, make_input(251 * 4096))


def zeros_file(n):
    return _ensure(f"zeros_{n}.bin", n, bytes(1 << 20))


def read_input(name):
    with open(os.path.join(INPUTS, name), "rb") as f:
        return f.read()


# ---------------------------------------------------------------- running the implementation

class Run:
    def __init__(self, code, out, err, seconds, peak=None):
        self.code, self.out, self.err, self.seconds, self.peak = code, out, err, seconds, peak

    def lines(self):
        text = self.out.replace("\r\n", "\n").replace("\r", "\n")
        return [ln.rstrip() for ln in text.split("\n") if ln.strip()]

    def token(self):
        parts = self.out.split()
        return parts[0] if parts else ""

    def first_err(self):
        err = self.err.strip()
        return err.splitlines()[0][:200] if err else ""


def peak_memory(p):
    """Peak memory of a finished child process, in bytes, or None when it can't be measured.
    Windows: peak private (committed) memory, so a memory-mapped file doesn't count against it.
    macOS/Linux: the largest resident size of any child so far, which is close enough for this test."""
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            class Counters(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                    (name, ctypes.c_size_t) for name in (
                        "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
                        "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]

            c = Counters()
            c.cb = ctypes.sizeof(c)
            psapi = ctypes.WinDLL("psapi")
            psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
            psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
            if not psapi.GetProcessMemoryInfo(int(p._handle), ctypes.byref(c), c.cb):
                return None
            return c.PeakPagefileUsage
        import resource
        rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        return rss if sys.platform == "darwin" else rss * 1024
    except Exception:
        return None


def run(args, stdin=b"", timeout=120):
    start = time.perf_counter()
    p = subprocess.Popen(CMD + args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         cwd=INPUTS)
    try:
        out, err = p.communicate(stdin, timeout=timeout)
    except subprocess.TimeoutExpired:
        p.kill()
        p.communicate()
        return Run(None, "", f"timed out after {timeout}s", time.perf_counter() - start)
    return Run(p.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace"),
               time.perf_counter() - start, peak_memory(p))


def report(name, ok, expected=None, got=None, r=None):
    global passed, failed
    if ok:
        passed += 1
        print(f"  PASS  {name}")
        return
    failed += 1
    print(f"  FAIL  {name}")
    if expected is not None:
        print(f"        expected: {expected}")
    if got is not None:
        print(f"        got:      {got}")
    if r is not None and r.first_err():
        print(f"        stderr:   {r.first_err()}")


def shown(r, value):
    text = value if value else "(nothing on stdout)"
    if r.code is None:
        return text + "   [timed out]"
    return text + (f"   [exit code {r.code}]" if r.code != 0 else "")


def expect_digest(name, args, expected, stdin=b"", timeout=120):
    """Pass when the first word of the output is the expected hex and the exit code is 0.
    Comparing only the first word keeps steps 1-4 passing after step 5 adds '  <name>' to each line."""
    r = run(args, stdin, timeout)
    got = r.token()
    report(name, got == expected and r.code == 0, expected, shown(r, got), r)
    return r


def expect_lines(name, args, expected_lines, stdin=b""):
    r = run(args, stdin)
    got = r.lines()
    ok = got == expected_lines and r.code == 0
    report(name, ok, " / ".join(expected_lines), shown(r, " / ".join(got)), r)
    return r


# ---------------------------------------------------------------- the steps

def step1():
    expect_digest("empty input on stdin", [], h(0), b"")
    expect_digest('"a" on stdin', [], HASH_A, b"a")
    expect_digest('"hello world" on stdin', [], HASH_HELLO_WORLD, b"hello world")
    for n in (1, 2, 3, 4, 5, 6, 7, 8, 63, 64):
        expect_digest(f"{n}-byte file", [pattern_file(n)], h(n))


def step2():
    for n in (65, 127, 128, 129, 1023, 1024):
        expect_digest(f"{n}-byte file", [pattern_file(n)], h(n))


def step3():
    for n in (1025, 2048, 2049, 3072, 3073, 5120, 102400):
        expect_digest(f"{n}-byte file", [pattern_file(n)], h(n))


def step4():
    expect_digest("-l 64 on the 1025-byte file", ["-l", "64", pattern_file(1025)], h(1025, nbytes=64))
    expect_digest("-l 131 on the 102400-byte file", ["-l", "131", pattern_file(102400)], h(102400, nbytes=131))
    expect_digest("--length 16 on the 64-byte file", ["--length", "16", pattern_file(64)], h(64, nbytes=16))


def step5():
    a, b, c = pattern_file(1025), pattern_file(2048), pattern_file(2049)
    expect_lines("two files, one '<hex>  <name>' line each, in order", [a, b],
                 [f"{h(1025)}  {a}", f"{h(2048)}  {b}"])
    data = read_input(c)
    expect_lines("no file name reads stdin, name shown as -", [], [f"{h(2049)}  -"], stdin=data)
    expect_lines("the name - also reads stdin", ["-"], [f"{h(2049)}  -"], stdin=data)
    expect_lines("--no-names prints only the digest", ["--no-names", c], [h(2049)])


def step6():
    a, b = pattern_file(1024), pattern_file(2048)
    r = run([a, "does_not_exist.bin", b])
    want = [f"{h(1024)}  {a}", f"{h(2048)}  {b}"]
    problems = []
    if r.lines() != want:
        problems.append("stdout should be the two digest lines")
    if not r.err.strip():
        problems.append("nothing was printed to stderr")
    if r.code in (0, None):
        problems.append(f"exit code was {r.code}, expected non-zero")
    report("missing file: error on stderr, keep going, non-zero exit", not problems,
           " / ".join(want) + "   + a stderr message + non-zero exit",
           "; ".join(problems) + "   stdout: " + (" / ".join(r.lines()) or "(nothing)"), r)

    # Piped input arrives in whatever pieces the OS hands over. A classic bug: finishing a full
    # 1024-byte chunk as soon as it fills, before knowing it's the last one (so it misses ROOT).
    expect_digest("exactly 1024 bytes piped on stdin", [], h(1024), stdin=read_input(a))
    expect_digest("102400 bytes piped on stdin", [], h(102400), stdin=read_input(pattern_file(102400)))

    n = 2_000_000_000 if BIG else 268_435_456
    r = expect_digest(f"{n:,} bytes of zeros gives the right digest", [zeros_file(n)], ZEROS_HASH[n], timeout=3600)
    limit = 128 * 2**20
    if r.peak is None:
        print("        Could not measure memory here. Watch it in Task Manager: it should stay small.")
    else:
        report("the file is read in pieces, not loaded whole (peak memory)", r.peak < limit,
               f"under {limit // 2**20} MB", f"{r.peak / 2**20:.0f} MB")
    print(f"        took {r.seconds:.1f}s" + ("" if BIG else ". Add --big for the challenge's 2 GB file."))


def step7():
    f = pattern_file(1025)
    expect_digest("--keyed with the test key on stdin", ["--keyed", f], h(1025, "keyed_hash"), stdin=KEY)
    r = run(["--keyed", f], stdin=b"whats the Elvish word for frienD")
    got = r.token()
    report("a different 32-byte key gives a different digest",
           r.code == 0 and len(got) == 64 and got != h(1025, "keyed_hash"),
           "a 64-character digest that differs from the test key's", shown(r, got), r)
    r = run(["--keyed", f], stdin=b"too short")
    report("a 9-byte key is rejected with a non-zero exit", r.code not in (0, None),
           "non-zero exit code", f"exit code {r.code}", r)
    r = run(["--keyed", f], stdin=KEY + b"!")
    report("a 33-byte key is rejected with a non-zero exit", r.code not in (0, None),
           "non-zero exit code", f"exit code {r.code}", r)


def step8():
    f = pattern_file(1025)
    expect_digest("--derive-key with the test context", ["--derive-key", CONTEXT, f], h(1025, "derive_key"))
    expect_digest("--derive-key with the input on stdin", ["--derive-key", CONTEXT], h(1025, "derive_key"),
                  stdin=read_input(f))
    r = run(["--derive-key", "some other context", f])
    got = r.token()
    others = {h(1025, "derive_key"), h(1025), h(1025, "keyed_hash")}
    report("a different context gives a digest unlike the plain, keyed and test-context ones",
           r.code == 0 and len(got) == 64 and got not in others,
           "a fresh 64-character digest", shown(r, got), r)


def step9():
    global passed, failed
    modes = (("hash", lambda f: ["-l", "131", f], b""),
             ("keyed_hash", lambda f: ["--keyed", "-l", "131", f], KEY),
             ("derive_key", lambda f: ["--derive-key", CONTEXT, "-l", "131", f], b""))
    failures = []
    for n in sorted(CASES):
        f = pattern_file(n)
        marks = []
        for mode, make_args, stdin in modes:
            r = run(make_args(f), stdin)
            ok = r.token() == CASES[n][mode] and r.code == 0
            passed += ok
            failed += not ok
            marks.append(f"{mode.split('_')[0]} {'ok' if ok else 'FAIL'}")
            if not ok:
                failures.append((n, mode, r))
        print(f"  {'PASS' if all(m.endswith('ok') for m in marks) else 'FAIL'}  {n:>6} bytes: {', '.join(marks)}")
    if failures:
        n, mode, r = min(failures, key=lambda x: x[0])
        modes_failing = {m for _, m, _ in failures}
        if "hash" not in modes_failing:
            hint = "only keyed/derive fail, so look at mode setup (steps 7 and 8)"
        elif n <= 64:
            hint = "look at block handling (step 1)"
        elif n <= 1024:
            hint = "look at chunk handling (step 2)"
        else:
            hint = "look at the tree (step 3)"
        print(f"        Shortest failure: {n} bytes, {mode}. Fix that one first: {hint}.")
        if r.first_err():
            print(f"        stderr: {r.first_err()}")


def step10():
    global warnings
    threads = max(2, os.cpu_count() or 2)
    small = [pattern_file(n) for n in (0, 1, 64, 1024, 1025, 3073, 102400)]
    odd = _ensure(f"input_{ODD_PATTERN_LEN}.bin", ODD_PATTERN_LEN, make_input(251 * 4096))
    zeros = zeros_file(268_435_456)
    files = small + [odd, zeros]
    want = [f"{h(n)}  {f}" for n, f in zip((0, 1, 64, 1024, 1025, 3073, 102400), small)]
    want += [f"{ODD_PATTERN_HASH}  {odd}", f"{ZEROS_HASH[268_435_456]}  {zeros}"]

    r1 = run(["--num-threads", "1"] + files, timeout=3600)
    report(f"--num-threads 1: {len(files)} files, right answers, in order", r1.lines() == want and r1.code == 0,
           f"{len(want)} lines matching the expected digests", shown(r1, f"{len(r1.lines())} lines, "
           f"{sum(a == b for a, b in zip(r1.lines(), want))} correct"), r1)
    rn = run(["--num-threads", str(threads)] + files, timeout=3600)
    report(f"--num-threads {threads}: same answers, same order", rn.lines() == want and rn.code == 0,
           f"{len(want)} lines matching the expected digests", shown(rn, f"{len(rn.lines())} lines, "
           f"{sum(a == b for a, b in zip(rn.lines(), want))} correct"), rn)

    # Timing on one big file: the speedup has to come from splitting a single file, not just from
    # hashing different files at once. The files were read above, so the OS should have them cached.
    for name, digest in ((odd, ODD_PATTERN_HASH), (zeros, ZEROS_HASH[268_435_456])):
        t1 = run(["--num-threads", "1", "--no-names", name], timeout=3600)
        tn = run(["--num-threads", str(threads), "--no-names", name], timeout=3600)
        ok = t1.token() == digest and tn.token() == digest and t1.code == 0 and tn.code == 0
        report(f"one big file ({name}) split across {threads} threads gives the right digest", ok,
               digest, shown(tn, tn.token()), tn)
        if ok and tn.seconds > 0:
            speedup = t1.seconds / tn.seconds
            print(f"        1 thread {t1.seconds:.2f}s, {threads} threads {tn.seconds:.2f}s, speedup {speedup:.1f}x")
            if speedup < 1.2 and t1.seconds >= 0.5:
                warnings += 1
                print("  WARN  More threads were barely faster. The answers are right, so either this file isn't")
                print("        really being split across threads, or the threads are waiting on each other")
                print("        (often the garbage collector, when every block allocates new arrays).")


STEPS = {1: step1, 2: step2, 3: step3, 4: step4, 5: step5, 6: step6, 7: step7, 8: step8, 9: step9, 10: step10}


# ---------------------------------------------------------------- main

def default_cmd():
    found = [p for p in glob.glob(os.path.join(ROOT, "csharp", "bin", "*", "net*", "ccb3sum*"))
             if os.path.basename(p) in ("ccb3sum.exe", "ccb3sum")]
    if not found:
        print("No C# build found. From the blake3 folder, run:  dotnet build csharp")
        sys.exit(2)
    return [max(found, key=os.path.getmtime)]


def main():
    global CMD, BIG
    argv = sys.argv[1:]
    if "--" in argv:
        i = argv.index("--")
        argv, cmd = argv[:i], argv[i + 1:]
    else:
        cmd = None
    BIG = "--big" in argv
    argv = [a for a in argv if a != "--big"]
    if not argv or any(a in ("-h", "--help") for a in argv):
        print(__doc__)
        return 2
    if "all" in argv:
        steps = sorted(STEPS)
    else:
        try:
            steps = sorted({int(a) for a in argv})
        except ValueError:
            steps = []
        if not steps or any(s not in STEPS for s in steps):
            print(f"Steps are 1 to 10, or 'all'. Got: {' '.join(argv)}")
            return 2

    # The implementation runs inside .inputs/, so turn paths that exist here into absolute ones.
    # The first word is the program: only a real file counts, so "python" or "go" on the PATH is
    # never confused with the python/ or go/ folder.
    cmd = cmd or default_cmd()
    CMD = [os.path.abspath(t) if (os.path.isfile(t) if i == 0 else os.path.exists(t)) else t
           for i, t in enumerate(cmd)]
    os.makedirs(INPUTS, exist_ok=True)
    print("Checking: " + " ".join(CMD))

    for s in steps:
        print(f"\nStep {s}: {TITLES[s]}")
        try:
            STEPS[s]()
        except OSError as e:
            print(f"  Could not start the program: {e}")
            return 2

    print(f"\n{passed} passed, {failed} failed" + (f", {warnings} warning(s)" if warnings else ""))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
