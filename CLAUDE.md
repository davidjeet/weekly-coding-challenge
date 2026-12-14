# weekly-coding-challenge

David's repo for John Crickett's weekly Coding Challenges (codingchallenges.fyi). Public on GitHub.

## Who writes what

- **David writes the C# himself.** Claude plans, explains, gives hints and reviews code when asked. Do not write
  solution code in any `csharp/` folder unless David explicitly asks for it. Prefer a hint or a question over an answer.
  The one exception: guidance comment blocks in coaching mode (below).
- **v2: Go and Python ports**, done with Claude's help after the C# version passes. Each port is checked by the same
  `tools/check.py` (`python tools/check.py all -- <command>`).

## Coaching mode (BLAKE3, set 2026-12-13)

David codes one mini-step at a time and prompts Claude between them. The mini-step list and the current step live in
`blake3/PROGRESS.md`.

- **"go" / "next":** give the next mini-step: what to build and how to check it, in chat and as a guidance comment
  block at the top of each file he'll type in. **Comments only:** no code, no method signatures, no stubs. Constants
  copied from the spec and API names are fine. Mark each block `GUIDANCE, step Xx` so it's easy to find and remove.
- **"done":** run `dotnet build csharp`, run the mini-step's check from `PROGRESS.md`, and read his code. If something
  is wrong, point at the line and give a hint, not the fix.
- **When it passes:** delete only Claude's guidance blocks, tick the step in `PROGRESS.md` and add a log line, commit
  his code to `main` with a message naming the step (`BLAKE3 1a: ...`), and push.
- **Every reply after a passed step:** (1) a brief summary of what was done in plain 8th-grade English, (2) the step
  list: done, to do, and the next step. Then the TL;DR and the `Next:` line.

## Conventions

- One folder per challenge, named after the challenge (`blake3/`), with `plan.html`, `csharp/`, `go/`, `python/`, `tools/`.
- Plans and other documents are self-contained `.html` (inline CSS, no external requests). `README.md` and this file stay markdown.
- Work directly on `main`. No branches or pull requests.
- This repo is public: no personal details, and no mention of employers, interviews or job searches.

## Notes

- David's notes call the BLAKE3 challenge "BRC-3". Same thing.
- Each step's done-check is `python tools/check.py <steps>` run from the challenge folder, after `dotnet build csharp`.
