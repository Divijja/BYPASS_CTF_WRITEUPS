#!/usr/bin/env python3
"""The Machine That Never Ran - solver.

Reads the tray straight out of the binary, winds the spring 7 turns using the
stepping rules recovered from the function at 0x1003780, then decrypts the flag.

usage: python3 solve.py [path/to/the-machine]
"""
import struct
import sys

ROWS, COLS = 5, 6
PLUNGER = (2, 0, 3)          # row, col, face (args at 0x1002fcc)
TURNS = 7                    # seven inlined calls to step() in main

VBASE = 0x1000190 - 0x190    # .rodata: vaddr 0x1000190 <-> file offset 0x190
STATES, ROWPTRS, CIPHER = 0x1000330, 0x10003B0, 0x10003E0

# faces / directions: 0=N 1=E 2=S 3=W (tables at 0x1000200 and 0x1000240)
DR = (-1, 0, 1, 0)
DC = (0, 1, 0, -1)

# faces joined by each part at orientation 0 (jump table at 0x1000270)
FACES = {"B": (0, 1), "L": (0, 2), "F": (3, 0, 1), "X": (0, 1, 2, 3)}


def load(path):
    data = open(path, "rb").read()
    off = lambda va: va - VBASE
    ptrs = struct.unpack_from(f"<{ROWS}Q", data, off(ROWPTRS))
    parts = [data[off(p):off(p) + COLS].decode() for p in ptrs]
    flat = struct.unpack_from(f"<{ROWS * COLS}i", data, off(STATES))
    state = [list(flat[r * COLS:(r + 1) * COLS]) for r in range(ROWS)]
    return parts, state, data[off(CIPHER):off(CIPHER) + 64]


def step(parts, state, hits, r, c, face, parent=None):
    """One push arriving at (r, c) on `face`."""
    if not (0 <= r < ROWS and 0 <= c < COLS) or parts[r][c] not in FACES:
        return
    # orientation is sampled before the part turns
    opened = {(state[r][c] + f) % 4 for f in FACES[parts[r][c]]}
    if face not in opened or hits[r][c] > 1:
        return

    # meshed: some orthogonal neighbour other than the pusher already moved
    meshed = any(
        0 <= r + DR[d] < ROWS and 0 <= c + DC[d] < COLS
        and hits[r + DR[d]][c + DC[d]] > 0
        and (r + DR[d], c + DC[d]) != parent
        for d in range(4))
    turn = 3 if (hits[r][c] == 1 or meshed) else 1
    hits[r][c] += 1
    state[r][c] = (state[r][c] + turn) % 4

    # depth first, always in the order: face+1, opposite, face-1
    for out in ((face + 1) % 4, (face + 2) % 4, (face + 3) % 4):
        if out in opened:
            step(parts, state, hits, r + DR[out], c + DC[out],
                 (out + 2) % 4, (r, c))


def render(parts, state):
    return ["".join("." if p == "." else str(s) for p, s in zip(pr, sr))
            for pr, sr in zip(parts, state)]


def decrypt(tray, cipher):
    m = (1 << 64) - 1
    k = 0xCBF29CE484222325                      # FNV-1a 64
    for b in "\n".join(tray).encode():
        k = ((k ^ b) * 0x100000001B3) & m
    k = k or 1
    out = bytearray()
    for b in cipher:                            # xorshift64 (13, 7, 17)
        k ^= (k << 13) & m
        k ^= k >> 7
        # the binary XORs with the low byte here; <<17 can't change it
        k ^= (k << 17) & m
        out.append(b ^ (k & 0xFF))
    return bytes(out)


def main():
    parts, state, cipher = load(sys.argv[1] if len(sys.argv) > 1 else "the-machine")
    say = lambda *a, **k: print(*a, file=sys.stderr, **k)
    say("parts:", *parts, sep="\n  ")
    say("start:", *render(parts, state), sep="\n  ")
    for t in range(TURNS):
        step(parts, state, [[0] * COLS for _ in range(ROWS)], *PLUNGER)
        say(f"turn {t + 1}:", *render(parts, state), sep="\n  ")
    tray = render(parts, state)
    say("flag:", decrypt(tray, cipher).rstrip(b"\0").decode("latin1"))
    print("\n".join(tray))                      # stdout: only the answer tray


if __name__ == "__main__":
    main()
