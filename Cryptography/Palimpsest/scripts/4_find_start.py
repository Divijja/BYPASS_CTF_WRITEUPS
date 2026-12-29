#!/usr/bin/env python3
"""With step/flip/route fixed, recover the start wheel of every sample press,
then find what selects it: start = (window[k] + letter) % 10 for which wheel k?
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from machine import encrypt_letter, load, nums, pulse, run

presses = []  # (windows, letter, start wheel, previous path or None)
total = 0
for m in load("samples.json")["messages"]:
    pt, ct = nums(m["plaintext"]), nums(m["ciphertext"])
    total += len(pt)
    ends, t = {}, 0
    for length, win in zip(m["word_lengths"], m["word_end_windows"]):
        t += length
        ends[t] = tuple(win)
    layer, back = {(tuple(m["start_windows"]), (False,) * 10)}, []
    for t, (x, c) in enumerate(zip(pt, ct)):
        links = {}
        for win, rev in layer:
            if encrypt_letter(x, win) != c:
                continue
            for start in range(10):
                w2, r2, _ = pulse(start, win, rev)
                if ends.get(t + 1, w2) == w2:
                    links.setdefault((w2, r2), []).append(((win, rev), start))
        assert links, (m["id"], t)
        back.append(links)
        layer = set(links)
    chain = []
    for links in reversed(back):                 # keep only states that survive to the end
        edges = [e for state in layer for e in links[state]]
        chain.append(edges)
        layer = {state for state, _ in edges}
    prev = None
    for x, edges in zip(pt, reversed(chain)):
        if len(edges) != 1:
            prev = None
            continue
        (win, rev), start = edges[0]
        presses.append((win, x, start, prev))
        prev = pulse(start, win, rev)[2]
    print(m["id"], "consistent end to end")
print(f"start wheel known for {len(presses)} of {total} presses\n")

print("start == (window[k] + letter) % 10")
fits = lambda k, win, x, start: (win[k] + x) % 10 == start
for k in range(10):
    print(f"  k = wheel {k:<17}{sum(fits(k, *p[:3]) for p in presses):4} / {len(presses)}")
linked = [p for p in presses if p[3]]
for name, pick in (("previous start", lambda p: p[0]), ("previous last wheel", lambda p: p[-1])):
    print(f"  k = {name:<23}{sum(fits(pick(p[3]), *p[:3]) for p in linked):4} / {len(linked)}")

print("\ninitial cursor")
records, messages = load("short_records.json")["records"], load("samples.json")["messages"]
for k in range(10):
    a = sum(run(r["start_windows"], r["plaintext"], cursor=k)[:2] == (r["ciphertext"], r["windows_after_each_press"]) for r in records)
    b = sum(run(m["start_windows"], m["plaintext"], cursor=k)[0] == m["ciphertext"] for m in messages)
    print(f"  wheel {k}: traces {a:2}/{len(records)}  samples {b}/{len(messages)}")
