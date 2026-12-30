# The Vaccine Courier: Write-up

CTF: BYPASS\_CTF · Points: 100 · Challenge author: jasuskixd

## Overview

We get one file, `The_Vaccine_Courier.dat`, and a hint: understand how the sender protected the information before it was lost. The solve has two stages. First I decoded five damaged blocks into a token. Then I used the token to open a chain of 22 encrypted notes, where each answer is the key to the next. I solved everything with Python.

Flag: `BYPASS_CTF{50m3wh3r3_83y0nd_7h3_w4ll}`

## First look

`file` only reported `data`, but the hex dump showed a `VAC4` magic, a 4-byte little-endian length and then plain JSON.

```python
raw = open('The_Vaccine_Courier.dat', 'rb').read()
D = json.loads(raw[8:])
```

The JSON has two parts: `records` (the five protected blocks) and `notebook` (a salt, the encryption rule and 22 pages).

## Stage 1: recovering the token

Each record states its own rule. I decoded each one and concatenated the bytes.

1. Extended Hamming (8,4): I picked the nearest codeword for each of the 18 words. Every word was one bit off.
2. Affine Boolean code: 64 possible messages, so I compared each 32-bit word against all of them.
3. Binary basis code: the same nearest-codeword search over 256 messages.
4. Convolutional code: Viterbi decoding with four states, ending in state 0. The best path had Hamming distance 5.
5. Polynomial over F257: I interpolated random sets of 10 points until at most 4 of the 22 rows disagreed.

The token is the hex of those bytes:

```
d8bfe0cff663d0af055fb88a36b354ba9c312dc13520e652d1a712acb57fe86bd8794e209d0f1d47ea5cb37f4e5263419e
```

## Stage 2: the notebook

For page n, the key is `SHA256(previous_answer || salt)`. The keystream is `HMAC-SHA256(key, uint16be(n) || uint32be(counter))`. XOR it with the base64-decoded body, then zlib-inflate. Each page carries a SHA-256 of its plaintext, so a wrong answer shows up immediately.

```python
def dec(n, prev):
    pg = D['notebook']['pages'][n-1]
    key = hashlib.sha256(prev.encode() + salt).digest()
    body = base64.b64decode(pg['body'])
    ks, c = b'', 0
    while len(ks) < len(body):
        ks += hmac.new(key, n.to_bytes(2,'big') + c.to_bytes(4,'big'), hashlib.sha256).digest()
        c += 1
    pt = zlib.decompress(bytes(a ^ b for a, b in zip(body, ks)))
    assert hashlib.sha256(pt).hexdigest() == pg['sha256']
    return pt
```

## Notes 1 to 7

1. Two mixed polynomials: the sum and product of each pair don’t depend on order. I decoded both with Berlekamp-Welch, then split them using the polynomial square root of S² − 4P.
2. Binary fragments: I parsed each as both header formats, kept the blocks with a valid CRC32, and ran a depth-first search for the chain matching the archive SHA-256.
3. Spread spectrum: the pilot gave 3 samples per chip plus one extra on every 19th. I searched start offset, code and polarity against the sync bits, then deinterleaved and Hamming-corrected.
4. Huffman telegraph: I brute-forced the four missing code lengths and both bit bursts, and checked the CRC32.
5. F31 chained cipher: a majority vote gave the channel permutation. RANSAC on 7 samples recovered the affine map despite 9 bad outputs.
6. GF(2) affine map: RANSAC for each output bit, then I inverted the 20×20 system.
7. Lost modulus: GCDs of `a*b+c-result` gave p = 65543. The tag map was gain 16557, bias 28441. After undoing it, the method from note 1 worked again.

## Notes 8 to 14

8. Phase mesh: I initialised each node by a two-hop majority vote from the anchor, then iterated. This exposed 260 bad edges.
9. Unknown lexicon: backtracking over the ways to split each example, always taking the most constrained one first. Only one dictionary fit.
10. Postfix calculator: I tried all 720 operator assignments and kept the one with exactly 5 failed calibrations.
11. F257 affine map: RANSAC again, requiring 5 bad probes with one wrong cell each.
12. Unknown exponents: I brute-forced each odd exponent, then inverted it modulo 65536.
13. Big integer: the two tags picked valid roots modulo each prime, and CRT combined them.
14. Fractional-linear map: I fitted it from 3 random probes until exactly 9 disagreed, then applied the inverse.

## Notes 15 to 22

15. Degree-nine polynomial: evaluated at every element of F1000003 to find the roots.
16. Stripes: XOR of the six surviving lanes rebuilds the missing one. I then read 48 bytes at offset 256.
17. 32-bit linear map: RANSAC for each output bit over 100 probes, then inversion.
18. Bit permutation and mask: a majority vote matched each output bit to its input bit, followed by Hamming(7,4) correction.
19. Homography: the source point lies in a grid of only 121 candidates, so I matched them against the answer’s SHA-256 instead of solving the homography.
20. Square updates: applied the operations in reverse, subtracting instead of adding.
21. Erasure code: interpolated six coefficients per stripe from the seven surviving lanes.
22. The last page is the flag.

## Takeaways

- Redundancy tells you the method. Errors with unknown positions call for Berlekamp-Welch, majority voting or RANSAC.
- The per-page hashes make the chain easy to debug, because every answer is verified before moving on.
- Some shortcuts are fair: a small answer space plus a published hash (note 19) is enough on its own.

## Flag

```
BYPASS_CTF{50m3wh3r3_83y0nd_7h3_w4ll}
```

## Running the solver

Put `solve.py` and `The_Vaccine_Courier.dat` in the same folder. It needs Python 3 and NumPy.

```
python3 solve.py The_Vaccine_Courier.dat
```

The last line printed is the flag.
