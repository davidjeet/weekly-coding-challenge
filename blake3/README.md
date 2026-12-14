# BLAKE3 Hash (Coding Challenge #149)

Challenge: <https://codingchallenges.substack.com/p/coding-challenge-149-blake3-hash>

Build `ccb3sum`, a clone of the official `b3sum` tool: the BLAKE3 hash from scratch, then a `b3sum`-style command line
(`-l`, `--no-names`, `--keyed`, `--derive-key`), plus a stretch step for parallel hashing (`--num-threads`).

**Plan:** [`plan.html`](plan.html), ten steps with what to build and how to know each one is done. Open it in a browser.

## Build and check

In Visual Studio, open `blake3.slnx` (File > Open > Project/Solution). VS 2026 supports .NET 10 fully; VS 2022 17.14
builds it but warns that .NET 10 isn't supported there. From the command line:

```
cd blake3
dotnet build csharp
python tools/check.py 1          # one step
python tools/check.py all        # steps 1 to 10
python tools/check.py 6 --big    # step 6 with the challenge's 2 GB file
python tools/check.py all -- <command>   # check the Go or Python port instead
```

The checker's expected answers come from the official BLAKE3 test vectors (`tools/test_vectors.json`, from the
[BLAKE3 repo](https://github.com/BLAKE3-team/BLAKE3)) and the challenge text. No Rust or `b3sum` install needed.
Test inputs are generated into `.inputs/` (gitignored).

## Status

- C#: in progress, one mini-step at a time. See [`PROGRESS.md`](PROGRESS.md).
- Go: v2
- Python: v2
