# Palimpsest — crypto (150)

> An old field cipher machine turned up in an archive, together with a stack of its traffic. The wiring diagram survived in full — but the page of the manual that described how the wheels advance between keypresses is gone. Reconstruct the missing mechanism from the surviving traffic, decrypt the final message, and recover the key.
>
> Author: `devjr`

**Flag:** `BYPASS_CTF{the_quill_remembers_which_way_it_last_turned}`

---

## TL;DR

A 10-wheel rotor machine with fully public wiring but an **unknown stepping rule**. Each keypress sends a *pulse* through a tree of wheels. The rule depends on two pieces of state the windows never show: a **direction bit per wheel** and a **cursor** (the wheel where the last pulse ended). I inferred the hidden per-keypress moves from the sample messages, read the routing and flip rules off them, then found that the next pulse starts at `(window[cursor] + letter) % 10`. The full mechanism reproduces every trace and sample exactly, so the final message decrypts and gives the AES-GCM key.

---

## Recon

| File | What it gives |
|---|---|
| `machine.json` | Wiring, inverses, wheel tree, engage sets, letter path |
| `short_records.json` | 14 short traces with windows after **every** keypress (21 presses in total) |
| `samples.json` | 7 messages, 338 letters, windows only at the **end of each word** |
| `final.json` | Target: start windows and ciphertext only |
| `flag.enc` | AES-256-GCM box |

The letter encryption is given:

```python
for w in letter_path:                     # 9 4 7 1 3 6 8 0 2 5
    x = (wiring[w][(x + window[w]) % 26] - window[w]) % 26
```

The wheels form a rooted tree:

```
              0
          /       \
        1           2
      /   \       /   \
     3     4     5     6
    / \    |
   7   8   9
```

Each wheel also has an *engage set*, a list of window positions with no documented purpose.

The key is `SHA256("PALIMPSEST-v1|" + plaintext + "|" + end_windows)`. The README warns that the final plaintext is random code groups, so an almost-right mechanism gives no readable hint. It has to be exact.

## Reversing the stepping

### 1. What the calibration traces show

Diffing the windows in `short_records.json` gives three facts:

- Wheels step **after** the letter is encrypted.
- The wheels that move always form a **connected piece of the tree**, each by exactly one position.
- First presses always move `+1`, but later presses sometimes move a wheel `-1`.

```
R12  press 1:  wheel 3 +1, wheel 7 +1
     press 2:  wheel 3 +1, wheel 7 -1      <-- wheel 7 has reversed
     press 3:  wheel 4 +1, wheel 9 +1
```

So there is **hidden state**: the windows alone don't decide the next step. Twenty-one presses were not enough to pin the rule down.

### 2. Recovering the hidden moves in the samples

The samples hide the per-keypress windows, but two constraints leak them:

- the windows before each press must encrypt that letter to the **known ciphertext letter**, which rejects about 25 in 26 wrong states;
- the moves must add up to the **word-end windows**.

I ran a beam search over connected ±1 moves with a forward-backward pass to score them (`2_infer_moves.cpp`). It recovered **167 of 338 moves with over 90% confidence**, without assuming any stepping rule.

### 3. Routing: what the engage sets do

Listing those moves in order showed a pulse walking the tree. After a wheel steps:

- if it **lands on an engage position**, the pulse goes **up** to its parent;
- otherwise it goes **down** to a child: the first if the wheel runs forward, the last if reversed;
- it stops at a dead end or at a wheel already visited on this press.

This alone explained **153 of 179** presses (`3_check_routing.py`). The misses came from wheels changing direction in the middle of a pulse.

### 4. Direction flips

Starting wheels never flipped, only wheels reached from another wheel. Comparing the two windows after both had stepped separated the cases:

| Pulse | Windows after stepping | Flips? |
|---|---|---|
| 3 → 7 (R12) | 5 > 3 | yes |
| 1 → 0 (R13) | 17 > 13 | yes |
| 0 → 2 (R13) | 13 < 17 | no |
| 4 → 9 (S2) | 21 = 21 | no |

A wheel flips **iff the previous wheel's window is greater than its own**. The flip happens before the child is chosen, so it also changes the route.

With that fixed, only the start wheel was unknown, giving 10 options per press. An exact search was then consistent with all 7 samples from end to end, and it fixed the start wheel for **313 of 338** presses.

### 5. What picks the start wheel

This was the hardest part. The starts looked uniformly random, and linear tests mod 2 and mod 5, argmin/argmax selectors and simple hashes of the visible state all failed.

A broad scan finally turned up a weak signal: `(window[k] + letter) % 10` matched about twice as often as chance for *several* fixed wheels `k`. That suggested the formula was right but `k` was moving. Testing candidates for `k` (`4_find_start.py`):

| k | Matches |
|---|---|
| best fixed wheel | 74 / 313 |
| wheel where the previous pulse started | 124 / 301 |
| **wheel where the previous pulse ended** | **301 / 301** |

For the first press there is no previous pulse, so I tried all ten wheels. Only **wheel 7** reproduces everything (14/14 traces, 7/7 samples).

### The missing manual page

```python
rev    = [False] * 10    # hidden: direction of each wheel
cursor = 7               # hidden: wheel where the last pulse ended

def step(x):             # x = PLAINTEXT letter just typed, 0..25
    w, prev, seen = (window[cursor] + x) % 10, None, set()
    while w exists and w not in seen:
        seen.add(w)
        cursor = w
        window[w] += -1 if rev[w] else +1            # step (mod 26)
        if prev is not None and window[prev] > window[w]:
            rev[w] = not rev[w]                      # flip
        prev = w
        if window[w] in engage[w]:  w = parent[w]    # up
        elif rev[w]:                w = last child   # down
        else:                       w = first child
```

## Decrypting the final message

The start wheel depends on the *plaintext* letter, so decryption runs one letter at a time: decrypt at the current windows, then step with the recovered letter.

```
$ python3 scripts/solve.py
[+] 14/14 traces and 7/7 samples reproduced
[+] plaintext  : WBRBCZARZGIIEJVULRSXDDFPSNKEJYGXLKRGODGNBVJFIZPH
[+] end windows: 10,14,17,14,6,25,9,15,4,17
[+] key        : cf5a01829d3798f5aa400ffe779433dd11a128ddff99298025cd948fa9ddac7d
[+] flag       : BYPASS_CTF{the_quill_remembers_which_way_it_last_turned}
```

The plaintext is random code groups, as promised, so the real confirmation is the **GCM tag**, which verifies.

## Scripts

Run these from the top of the unzipped folder. `solve.py` is all you need for the flag.

| Script | Purpose |
|---|---|
| `scripts/solve.py` | Checks all traffic, then decrypts the flag (`pip install cryptography`) |
| `scripts/machine.py` | Cipher and recovered stepping rule, used by the others |
| `scripts/analysis/1_make_input.py` | Writes `in.txt` for the C++ step |
| `scripts/analysis/2_infer_moves.cpp` | Infers the hidden moves in the samples (step 2) |
| `scripts/analysis/moves.txt` | Saved output of that run, so you can skip the wait |
| `scripts/analysis/3_check_routing.py` | Tests the routing rule (step 3) |
| `scripts/analysis/4_find_start.py` | Recovers the start wheels and the cursor rule (step 5) |

These are cleaned-up versions of my working scripts. The dead-end scans from step 5 are left out.

To rerun the inference (several minutes at a beam of 20000; 1500 takes about a minute and gives a similar result):

```
python3 scripts/analysis/1_make_input.py
g++ -O3 -march=native -o infer_moves scripts/analysis/2_infer_moves.cpp
./infer_moves 20000 > moves.txt
```

## Takeaways

- The flag names the trick: **the quill remembers which way it last turned**, meaning the per-wheel direction bit.
- Known plaintext and ciphertext leak internal state even when the state isn't published: each letter is a 1-in-26 filter.
- Fix one rule at a time. Once routing and flips were exact, the start wheel became a clean dataset instead of a guess.
- When several fixed choices all score slightly above chance, the formula may be right and the *index* may be the hidden variable.
