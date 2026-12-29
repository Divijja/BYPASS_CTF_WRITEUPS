#!/usr/bin/env python3
"""Dead Air II solvers, rebuilt from the writeup (not the original session's code).

Running this file replays the final cipher using values printed in the writeup.
The other functions need the puzzle statements from the challenge itself.
"""
from itertools import combinations, permutations

# ---- values taken from the writeup ----
ROSTER  = "FEGCDHAB"
REPLAY  = set("FEA")
RADIO   = "235124304513146"
CONSOLE = "DDDDAGFFFAAGIFBEAGICBEEGICBBEHICCHHH"
MEMORY  = "BKHNGPJQMFDLCEA"
HOT     = set("DEILM")


# ---- 8. final cipher (verified against the writeup) ----
def last_broadcast(roster=ROSTER, replay=REPLAY, radio=RADIO,
                   console=CONSOLE, memory=MEMORY, hot=HOT, verbose=False):
    socket, direction, out = 0, 1, []          # socket is 0-based
    for beat, digit in enumerate(radio):
        voice = roster[beat % len(roster)]
        if voice in replay:                    # reverse BEFORE the hop
            direction = -direction
        hop = int(digit) + 1
        socket = (socket + direction * hop) % len(memory)
        bead = memory[socket]
        # pad = base-36 value (C=12, K=20), inferred from the two sample rows
        line = chr(ord("A") + (int(bead, 36) + beat) % 25)
        is_hot = line in hot
        pos = (socket + (hop if is_hot else -hop)) % len(console)
        out.append(console[pos])
        if verbose:
            print(voice, hop, bead, line, "HOT " if is_hot else "COLD", pos + 1,
                  "->", console[pos])
    return "".join(out)


# ---- 1. Dispatch: knights-and-knaves ordering ----
def dispatch(statements, voices="ABCDEFGH", liars=3):
    """statements: list of (speaker, claim); claim(slot) -> bool,
    where slot maps voice -> 0..7. Replay voices state the opposite."""
    found = []
    for order in permutations(voices):
        slot = {v: i for i, v in enumerate(order)}
        truth = [(who, claim(slot)) for who, claim in statements]
        for fake in combinations(voices, liars):
            if all(value != (who in fake) for who, value in truth):
                found.append(("".join(order), "".join(fake)))
    return found


# ---- 2. Power: match the six jobs to labels A-F ----
JOBS = {   # s = 5 sockets holding values mod 7, i = index on the ring
    "self+2next": lambda s, i: (s[i] + 2 * s[(i + 1) % 5]) % 7,
    "6-self":     lambda s, i: (6 - s[i]) % 7,
    "next":       lambda s, i: s[(i + 1) % 5],
    "self+prev":  lambda s, i: (s[i] + s[i - 1]) % 7,
    "self^2+1":   lambda s, i: (s[i] ** 2 + 1) % 7,
    "prev":       lambda s, i: s[i - 1],
}

def run_lamps(mapping, labels, strip):
    state = list(strip)
    for label in labels:
        state = [JOBS[mapping[label]](state, i) for i in range(5)]
    return state

def power(examples, labels="ABCDEF"):
    """examples: list of (label_sequence, input_strip, output_strip)."""
    found = []
    for perm in permutations(JOBS):
        mapping = dict(zip(labels, perm))
        if all(run_lamps(mapping, seq, a) == list(b) for seq, a, b in examples):
            found.append(mapping)
    return found


# ---- 5. Console: exact cover of a 6x6 grid ----
def console_tiling(plates, size=6):
    """plates: {letter: (pivot_rc, [(dr, dc), ...])}. The pivot stays put and
    offsets may turn by quarter turns. Include (0, 0) if the pivot is filled."""
    options = {}
    for name, ((r, c), offsets) in plates.items():
        opts, cur = set(), list(offsets)
        for _ in range(4):
            cells = frozenset((r + dr, c + dc) for dr, dc in cur)
            if all(0 <= y < size and 0 <= x < size for y, x in cells):
                opts.add(cells)
            cur = [(dc, -dr) for dr, dc in cur]    # clockwise
        options[name] = opts

    def search(left, filled):
        if not left:
            if len(filled) == size * size:
                yield "".join(filled[(y, x)] for y in range(size) for x in range(size))
            return
        name = min(left, key=lambda n: sum(not (o & filled.keys()) for o in options[n]))
        for cells in options[name]:
            if not (cells & filled.keys()):
                yield from search(left - {name}, {**filled, **dict.fromkeys(cells, name)})

    return list(search(frozenset(plates), {}))


# ---- 6. Memory: place beads from relative strides ----
def memory_circle(rows, fixed_bead, size=15):
    """rows: (caller, a, b, stride): b sits `stride` sockets clockwise of a.
    Replay callers have a and b swapped."""
    edges = {}
    for who, a, b, k in rows:
        if who in REPLAY:
            a, b = b, a
        edges.setdefault(a, []).append((b, k))
        edges.setdefault(b, []).append((a, -k))
    pos, todo = {fixed_bead: 0}, [fixed_bead]
    while todo:
        a = todo.pop()
        for b, k in edges.get(a, []):
            p = (pos[a] + k) % size
            if b not in pos:
                pos[b] = p
                todo.append(b)
            elif pos[b] != p:
                raise ValueError(f"conflict at bead {b}")
    if len(pos) != size or len(set(pos.values())) != size:
        raise ValueError("beads missing or overlapping")
    return "".join(sorted(pos, key=pos.get))


# ---- 7. Isolation: find the 5 HOT letters ----
def isolation(constraints, hot_count=5):
    """constraints: (letters_in_group, meter, pad1, pad2)."""
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXY"
    return ["".join(hot) for hot in combinations(letters, hot_count)
            if all(len(set(group) & set(hot)) == (meter - p1 - p2) % 36
                   for group, meter, p1, p2 in constraints)]


if __name__ == "__main__":
    answer = last_broadcast(verbose=True)
    print("\nanswer:", answer)
    assert answer == "EHFFAHAGHGFADFH", "does not match the writeup"
    print("matches the writeup")
