# Ashen Testament (200)

Author: jasuskixd

```
BYPASS_CTF{ashen_testament_f2bb92ca22d2d6683f745cf3da6b7e86}
```

## Solution

**1. Read the image format.** The `.img` is not a normal filesystem. It starts with `ASHN2`, a
32-byte SHA-256 digest, and a plain-text note describing the record types:

```
512-byte sectors; big endian; trailing CRC32
HIX2 seq:u16 tick:u32 id:8 prev:32 sha256:32
PLF2 medium:u8 local:u32 fragment:16
digest=SHA256(seq|tick|id|prev|payload); payload=(A|B) XOR prev
D,index:u8,size:u8,data; N=notation; stream=zlib
```

**2. Recover the dispatch key.** Each payload is split into two 16-byte halves on different media,
with nothing saying which halves belong together. I tried every pair against every index record
and kept those whose SHA-256 matched. Decoy records also match, so the real chain is the one
reached from the digest in the image header, following `prev` back to zero. Joining its `D`
payloads and inflating them gives:

```
DISPATCH-84FB9CCE9CC18DAB6F7C19E1EE1869C4F111ABEA6723CC54
```

**3. Decrypt the archives.** A `PLV4` manifest at offset 0xa7600 describes 55 archives stored in
`PLX4` sectors:

```
key  = SHAKE256("AT" || sequence as u32be || previous)
data = zlib.inflate(archive XOR key)
```

`previous` is the dispatch for archive 1, then the previous archive's two answers joined by a
line feed.

**4. Solve the puzzles.** Archives 1-54 hold two puzzles each. A wrong answer gives a wrong key,
so the next archive fails to inflate. That makes the chain check itself.

**5. Get the flag.** Archive 55 has no puzzle and decrypts straight to the flag.

## Files

- `solve.py`: steps 1-3 and 5, image to flag
- `solvers.py`: step 4, one function per puzzle, named by archive (`stage47_1` is archive 47, puzzle 1)

## Run

```
pip install numpy ortools sympy
python solve.py Ashen_Testament.img
```

Takes about 2 minutes. Puzzle texts, files and answers are written to `work/`.
