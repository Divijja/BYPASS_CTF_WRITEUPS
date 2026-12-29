"""Shared model of the PALIMPSEST machine: public cipher + recovered stepping."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHALLENGE = os.path.join(ROOT, "challenge")


def load(name):
    with open(os.path.join(CHALLENGE, name)) as f:
        return json.load(f)


M = load("machine.json")
WIRING, INVERSE, PATH = M["wiring"], M["wiring_inverse"], M["letter_path"]
PARENT = M["linkage"]["parent"]
CHILDREN = {int(k): v for k, v in M["linkage"]["children"].items()}
ENGAGE = [set(e) for e in M["engage"]]
INITIAL_CURSOR = 7


def nums(text):
    return [ord(c) - 65 for c in text]


def encrypt_letter(x, win):
    for w in PATH:
        x = (WIRING[w][(x + win[w]) % 26] - win[w]) % 26
    return x


def decrypt_letter(x, win):
    for w in reversed(PATH):
        x = (INVERSE[w][(x + win[w]) % 26] - win[w]) % 26
    return x


def pulse(start, win, rev):
    """Send one pulse in at wheel `start`. Returns (windows, directions, path)."""
    win, rev, path = list(win), list(rev), []
    w, prev = start, None
    while w is not None and w != -1 and w not in path:
        path.append(w)
        win[w] = (win[w] + (-1 if rev[w] else 1)) % 26      # step
        if prev is not None and win[prev] > win[w]:         # flip
            rev[w] = not rev[w]
        prev = w
        if win[w] in ENGAGE[w]:                             # route up
            w = PARENT[w]
        elif CHILDREN[w]:                                   # route down
            w = CHILDREN[w][-1] if rev[w] else CHILDREN[w][0]
        else:
            w = None
    return tuple(win), tuple(rev), path


def run(start_windows, text, decrypt=False, cursor=INITIAL_CURSOR):
    """Returns (output text, windows after each press, pulse path of each press)."""
    win, rev = tuple(start_windows), (False,) * 10
    out, trace, paths = "", [], []
    for ch in nums(text):
        y = decrypt_letter(ch, win) if decrypt else encrypt_letter(ch, win)
        plain = y if decrypt else ch
        win, rev, path = pulse((win[cursor] + plain) % 10, win, rev)
        cursor = path[-1]
        out += chr(65 + y)
        trace.append(list(win))
        paths.append(path)
    return out, trace, paths
