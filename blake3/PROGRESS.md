# BLAKE3 progress

David writes the C#, one mini-step at a time. Claude gives each step, checks it and commits it (see `../CLAUDE.md`,
"Coaching mode"). A step passes its check before the next one starts. Checks run from the `blake3` folder after
`dotnet build csharp`. "Checkpoint" means the debugging values in `plan.html`, step 1.

**Current step:** 1a, constants and message words

## Steps

### 1. Compression function: inputs up to 64 bytes
- [ ] 1a Constants and message words. Check: printed words match the "message words" checkpoint.
- [ ] 1b Starting state and G. Check: the "state at start" and "after the very first G call" checkpoints.
- [ ] 1c One round and the message permutation. Check: the "after round 1", "after the first permutation" and
      "after round 2" checkpoints.
- [ ] 1d Compress: 7 rounds and the output XORs. Check: the "after round 7", "output words" and "digest" checkpoints.
- [ ] 1e Real CLI: hash a file or stdin of up to 64 bytes. Check: `python tools/check.py 1`.

### 2. One chunk: up to 1024 bytes
- [ ] 2a ChunkState: chain blocks, hold back the last one, chunk-start flag on the first. Check: builds, code review.
- [ ] 2b Finish a chunk (chunk-end and root flags) and hash through it. Check: `python tools/check.py 1 2`.

### 3. The tree: any length
- [ ] 3a Output (a held-back final compression) and parent nodes. Check: `python tools/check.py 1 2` still green.
- [ ] 3b Hasher: chunks in a row, the CV stack, Update and Finalize. Check: `python tools/check.py 1 2 3`.

### 4. Extended output
- [ ] 4a Root output of any length (output counter 0, 1, 2, ...). Check: `python tools/check.py 1 2 3` still green.
- [ ] 4b `-l` / `--length`. Check: `python tools/check.py 1 2 3 4`.

### 5. File names, stdin and `--no-names`
- [ ] 5a Argument parsing: options in any order, then file names; none or `-` means stdin.
      Check: `python tools/check.py 1 2 3 4` still green.
- [ ] 5b Output lines: `digest  name`, stdin shown as `-`, and `--no-names`. Check: `python tools/check.py 1 2 3 4 5`.

### 6. Errors and big files
- [ ] 6a Stream every input through a 64 KB buffer. Check: `python tools/check.py 1 2 3 4 5 6`; the stdin, big-file
      and memory lines pass (the missing-file line may still fail).
- [ ] 6b Missing or unreadable file: stderr, carry on, non-zero exit at the end.
      Check: `python tools/check.py 1 2 3 4 5 6`, then `python tools/check.py 6 --big`.

### 7. Keyed hashing
- [ ] 7a A key and base flags that reach every compression, chunks and parents. Normal mode passes the IV and no
      extra flag. Check: `python tools/check.py 1 2 3 4 5 6` still green.
- [ ] 7b `--keyed`: read all of stdin, exactly 32 bytes or an error. Check: `python tools/check.py 1 2 3 4 5 6 7`.

### 8. Key derivation
- [ ] 8a `--derive-key CONTEXT`: hash the context, then the input with that key.
      Check: `python tools/check.py 1 2 3 4 5 6 7 8`.

### 9. Every official test vector
- [ ] 9a All 105 comparisons; fix the shortest failure first. Check: `python tools/check.py 1 2 3 4 5 6 7 8 9`.
      **v1 is done here.**

### 10. Stretch: parallel hashing
- [ ] 10a `--num-threads N`; 1 keeps today's path. Check: `python tools/check.py 1 2 3 4 5 6 7 8 9` still green.
- [ ] 10b Many files at once, printed in the order given. Check: step 10's "same answers, same order" line.
- [ ] 10c One big file: recursive split, a file handle per worker, real chunk indexes, combine in order.
      Check: step 10's "one big file" lines.
- [ ] 10d Release build, measure, cut allocations if the speedup is low. Check: `python tools/check.py 10`, no warning.

## Log

One line per passed step: date, step, what changed.
