# Sable Waypoint (200 pts) - Writeup

**Flag:** `BYPASS_CTF{sable_waypoint_8b7d50e9025cd3bed12be7d41c92d9e6}`

## Steps

1. **Solved the picture**
   - Matched the six small colour plates (A-F) to places on the big 96x96 letter grid (tried all rotations/reflections).
   - Used the "SURVEY" distance list to check the positions. One distance (A-F) was wrong.
   - Read the letters under the markers, joined plates A to F, and base32-decoded them ("B32").
   - Result: `DISPATCH-5F3100691AD21B69D9C9035F8BB05A2953848C23088A9C43`

2. **Tried it as the flag - wrong**
   - Submitted `BYPASS_CTF{DISPATCH-5F31...}`. It was rejected.

3. **Worked out why**
   - A 200-point challenge should not be that easy.
   - I had been using a pasted copy of the image, and that copy loses hidden data.

4. **Went back to the original PNG (`Sable_Waypoint.png`)**
   - It has a text chunk `archive-record` and 55 hidden encrypted chunks (`aSTr`).
   - The note explains the scheme:
     - Each chunk = one page = `sequence number + ciphertext`.
     - Key = SHAKE256("SW" + sequence number + previous answers).
     - XOR the ciphertext with the key, then zlib-decompress to get an HTML page with puzzles.
     - Page 1 uses the DISPATCH string as the "previous" value.
     - Page n uses the answers of page n-1 (in printed order, joined by new lines).
     - The last page is the flag.

5. **Unlocked page 1** with the DISPATCH string from step 1.

6. **Solved the pages one by one (1 to 54)**
   - Each page has two puzzles (maths, scheduling, matching, decoding, etc.).
   - I wrote a small Python script for each puzzle (`s<page>.py`).
   - I joined the two answers and used them to unlock the next page.
   - If an answer was wrong, the next page would not decrypt, so that told me whether I was right.
   - Many puzzles also had a SHA-256 or CRC32 to confirm the answer.

7. **Page 55 decrypted to the flag.**

## Files in this folder

- `WRITEUP.md` - this file.
- `all_scripts.txt` - every script I used, combined into one file. Each script is copied exactly as it was; the `=== FILE: name ===` lines only separate them.
  - Part 1: helper scripts (`d.py` decrypts a page, `nx.py` opens the next page, `show.py` prints the puzzles) and the image-stage scripts.
  - Part 2: the page solvers `s1.py` ... `s54.py`.
- `answers_all_pages.txt` - the answers used for each page (the keys that unlock the next page).

## Tools

Python 3 with `numpy`, `ortools` (CP-SAT) and `sympy`, plus the standard library (`zlib`, `hashlib`, `fractions`).
