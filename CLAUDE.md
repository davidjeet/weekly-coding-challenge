# weekly-coding-challenge

David's repo for John Crickett's weekly Coding Challenges (codingchallenges.fyi). Public on GitHub.

## Who writes what

- **David writes the C# himself.** Claude plans, explains, gives hints and reviews code when asked. Do not write
  solution code in any `csharp/` folder unless David explicitly asks for it. Prefer a hint or a question over an answer.
- **v2: Go and Python ports**, done with Claude's help after the C# version passes. Each port is checked by the same
  `tools/check.py` (`python tools/check.py all -- <command>`).

## Conventions

- One folder per challenge, named after the challenge (`blake3/`), with `plan.html`, `csharp/`, `go/`, `python/`, `tools/`.
- Plans and other documents are self-contained `.html` (inline CSS, no external requests). `README.md` and this file stay markdown.
- Work directly on `main`. No branches or pull requests.
- This repo is public: no personal details, and no mention of employers, interviews or job searches.

## Notes

- David's notes call the BLAKE3 challenge "BRC-3". Same thing.
- Each step's done-check is `python tools/check.py <steps>` run from the challenge folder, after `dotnet build csharp`.
