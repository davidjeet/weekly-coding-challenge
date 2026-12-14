"""Write N bytes of the BLAKE3 test pattern: 0, 1, 2, ..., 250, 0, 1, ... (repeats every 251 bytes).

This is the input the official test vectors and the challenge use.

    python make_input.py 1025 input_1025.bin    # writes the file
    python make_input.py 1025 > input_1025.bin   # Git Bash / macOS only

Don't use the `>` form in Windows PowerShell 5.1: it re-encodes binary output and corrupts the file.
"""

import sys


def make_input(n: int) -> bytes:
    return bytes(i % 251 for i in range(n))


def main() -> int:
    if len(sys.argv) not in (2, 3) or not sys.argv[1].isdigit():
        print("usage: python make_input.py N [OUTFILE]", file=sys.stderr)
        return 2
    data = make_input(int(sys.argv[1]))
    if len(sys.argv) == 3:
        with open(sys.argv[2], "wb") as f:
            f.write(data)
    else:
        sys.stdout.buffer.write(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
