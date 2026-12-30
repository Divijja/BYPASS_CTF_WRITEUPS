# Marlene's Ledger - writeup material

Flag: `BYPASS_CTF{m3rcy_w45_n3v3r_4_num83r}`

## Structure
Four calibration puzzles -> SHA256 of their compact JSON answers is the first key.
Each of the 24 notebook pages is `zlib(base64 XOR HMAC-SHA256 keystream)`, keyed by
`SHA256(previous_answer || salt)`; the plaintext of page n is the puzzle whose answer keys page n+1.
Page 24 is the flag. Every page carries a SHA256 so each step is verified.

## Files
- `Marlenes_Ledger.json` - challenge file
- `solve_all.py` - single script that reproduces everything (stdlib only): `python solve_all.py Marlenes_Ledger.json`
  (calibration puzzles -> page decryption -> `note1()` ... `note23()` -> flag on page 24; every page is checked against its SHA256)

## Techniques per note
1 affine map over GF(31), random-subset consensus | 2 linear recurrence mod 65537, consensus |
3 GF(2) affine map, robust consensus | 4 prime/affine recovery + Berlekamp-Welch on sum & product, quadratic for the two polynomials |
5 phase mesh, majority vote | 6 per-channel affine fit + CRT w/ SHA check | 7 CYK-style DP |
8 triangular GF(2) system, unique quadratic pair per bit | 9 meet-in-the-middle subset | 10 stream cipher recovery |
11 Feistel tables | 12 per-prime consensus + CRT | 13 brute force a,b | 14 Berlekamp-Welch roots |
15 GF(2^8) affine map consensus | 16 recurrence consensus, run backward | 17 backtracking dictionary inference |
18 interaction-pair search | 19 GF(2) system | 20 discrete log, e-th powers | 21 CRT with tag disambiguation |
22 root brute force | 23 permutation + common parity mask recovery
