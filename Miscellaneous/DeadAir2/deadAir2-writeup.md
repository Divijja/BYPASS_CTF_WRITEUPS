# BYPASS CTF — Dead Air II Writeup

**Challenge:** Dead Air II (250 pts)
**Author:** jasuskixd
**Flag:** `BYPASS_CTF{l00k_f0r_th3_l1ght_6db9e88b07ac28f5c54184e1fdc87f0a5c0a99875234b495}`

## Premise

Twenty years after the Cordyceps outbreak, a FEDRA evacuation terminal has come back online, luring infected toward twelve survivors. The goal: restore a "workshop" of 8 subsystems, get both runners out through a floor plan, and silence a backup broadcast before nightfall. Each restored subsystem exposes a bit of evidence for the next, and some choices (notably a route split) are permanent.

I treated every logic puzzle as something to solve on paper first and only submit once I was confident — the dossier makes clear that scans share a pool of only 6 "battery cells" for the whole run and failed submissions raise a noise counter, so guessing was expensive.

## 1. Dispatch — "The missing patrol"

Eight voices (A–H) each checked in exactly once at an hourly slot from 08:30–15:30. 18 witness statements describe relative orderings ("3 apart", "within two", "next to", "closer to noon") — except three of the voices are *replays*, and replayed voices answer every yes/no question backwards.

This is a knights-and-knaves-style constraint satisfaction problem: brute force all 8! permutations of voices to slots, and for the "closer to noon" tie-break, there were four plausible tie-rules to try — only "higher position wins" on ties produced exactly one consistent solution.

**Result:** unique ordering `FEGCDHAB` (earliest → latest), with replay voices `F, E, A`.

## 2. Power — "The five lamps"

Six unlabeled switch "jobs" (self+2·next, 6−self, next lamp, self+previous, self²+1, previous lamp — all mod 7 on a 5-socket ring) needed to be matched to labels A–F using three worked examples. Brute-forcing all 6! label mappings against the examples gave a unique assignment, which I then applied to three "inventory" strips and spliced the outputs together.

**Result:** `113341225505405` (15 digits).

## 3. Radio — "Borrowed voices"

Fifteen pulses, each reading one digit of the Power code and one position of a caller's 7-digit tape, looping through the Dispatch roster. Replay callers' tapes get reversed before reading. Straightforward simulation once the indexing rule was pinned down.

**Result:** `235124304513146`.

## 4. Floor plan — "Two runners"

A 6×6 maze for two linked walkers (Mira follows my compass; Dev mirrors the command rotated by a dial that advances on certain tiles). Walls/closed bars stop only the walker that hits them; sharing a cell or trading places kills the run. I wrote a BFS over the joint state space (positions × dial × bar-state) and found **both** an EAST and a WEST exit were solvable in ≤32 moves — a genuine, irreversible fork, not a red herring.

I picked **EAST**, since its own route stamp ("normal plates, clockwise film, add both pads") matched the simpler rotation convention already established elsewhere.

**Result:** compass stream `NENWWWWSNNNNEENNNNN`, Exit locked to East.

## 5. Console — "The relay rack"

Nine tetromino-like "plates," each with a fixed pivot and four offset cells, had to tile a 6×6 grid exactly using only clockwise quarter-turns (EAST's "normal plates" rule). An exact-cover backtracking search found a unique tiling (verified by exhaustive enumeration — exactly one solution exists).

**Result:** `DDDDAGFFFAAGIFBEAGICBEEGICBBEHICCHHH` (read A1→F6).

## 6. Memory — "The spliced film"

Fifteen beads on a circle, socket 1 fixed at a known bead, sockets increasing clockwise. Fifteen witness rows gave relative stride offsets between callers — except replay callers have their listed endpoints swapped. I modeled it as a graph (BFS from the fixed socket) and got full agreement with zero conflicts across all 15 beads.

**Result:** `BKHNGPJQMFDLCEA`.

## 7. Isolation — "The wrong wires"

Exactly 5 of 25 letters (A–Y) are "HOT"; the rest "COLD." 25 group constraints each reference two "pad" positions (read from the Console/Radio/Memory codes) and a target meter value, combining as `needed_HOT_count = (meter − pad1 − pad2) mod 36` under the EAST ("add both pads") rule. Brute-forcing all C(25,5) = 53,130 combinations against all 25 constraints yielded one unique solution.

**Result:** `D, E, I, L, M`.

## 8. Shut down — "The last broadcast"

This was the one stage that wasn't pure logic — and it came in three parts.

**Live-lock repeaters (×3):** a real-time task — follow a marked light with the cursor once its ring vanishes, holding the mouse while a trace waveform is "wavy" and releasing when it goes flat, 12.8s per attempt, 9 successful rounds needed total. I played all three repeaters myself by hand until each passed.

**Antenna tuning (×3):** steer a joystick-relative cross into five rings per antenna, with the control mapping silently rotated by an unknown multiple of 90° — and on the third antenna, rotating a further 90° clockwise after *every* lock. I cleared the first two antennas manually; for the third, I built a small calibration routine (a short test nudge to infer the current rotation before committing to a steering direction) to keep up with the rotation changing mid-run, and used that to land all 5 locks.

**Final combined puzzle — "The last broadcast" cipher:** once everything else was restored, Shut down exposed one last synthesis puzzle tying every subsystem together, with each app now carrying an extra "cutoff note":

- **Dispatch:** the walk starts at socket 1, moving forward (EAST), stepping to the next voice in chronological roster order (`FEGCDHAB`) each beat, looping.
- **Power:** a replay voice reverses the walk's direction *before* that beat's hop; the new direction persists until the next replay.
- **Radio:** each beat's hop distance is one more than the corresponding Radio digit.
- **Memory:** read clockwise from socket 1 regardless of route; convert the landed bead to a pad value, add the (zero-indexed) beat number, wrap at 25 → picks a "Line" letter A–Y.
- **Isolation:** a Line letter in the isolated HOT set (`D,E,I,L,M`) is HOT; otherwise COLD.
- **Console:** starting from the landed bead's own socket number (reused directly as a position 1–36 on the Console rack), HOT moves forward one whole hop and COLD moves backward one whole hop (wrapping on the 36-cell rack), then copy that rack letter.

Chaining all of this for 15 beats reproduced the two given sample rows exactly (`F 3 C M HOT 16` and `E 4 K V COLD 34`), confirming the model, and extending it to all 15 beats gave the final answer.

**Result:** `EHFFAHAGHGFADFH`.

## Finish

Submitting that to Shut down brought every circuit to 8/8, the broadcast fell silent, and all twelve survivors made it through — along with the flag.

**Final flag:** `BYPASS_CTF{l00k_f0r_th3_l1ght_6db9e88b07ac28f5c54184e1fdc87f0a5c0a99875234b495}`