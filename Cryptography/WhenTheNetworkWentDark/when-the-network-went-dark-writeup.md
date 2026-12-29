# When the Network Went Dark: Writeup

**Category:** Crypto | **Points:** 200 | **Flag:** `BYPASS{the_infection_outlived_the_network_bb44fd920c4bb893a5893dbd70065310}`

## Challenge

We get `cordyceps.py` (the generator) and `recovered_signal.json` (its output). The flag is encrypted with a key that depends on:

- the 12 secret matrices S (38×6, one per prime), and
- the 6 "strain" columns of a hidden matrix H (144 rows).

The key is `sha256("CORDYCEPS/2\0" || json([matrices, sorted(strains)]))`. The flag is then XOR-encrypted with a SHAKE-256 stream and authenticated with an HMAC.

## 1. Reading the generator

There are 12 primes q between 8191 and 8287. For each prime:

- S is 38×6 and E is 13×6, both uniform mod q.
- 132 of the 144 rows are published. Each prime omits a different set of 12 rows, so every row is missing from exactly one prime.
- Each published row is `(t, g, a, b)` with `b = a·S + g·(H[t]·E) mod q`.

H[t] is a 13-vector of small integers built from z ∈ {-2..2}^6:

- the six z_i,
- the six cyclic products z_i·z_{i+1},
- the triple product z0·z2·z4.

H is the same across all primes. It is the only thing the 12 captures share.

Since g is public, I divide it out: a' = a/g and b' = b/g. That leaves

```
b' = a'·S + h_t·E   (mod q)
```

This looks like LWE, but the "noise" h_t·E is not small. E is uniform, so the noise is uniform-looking mod q. What is small is h_t, which lives in a hidden 13-dimensional integer lattice. That makes it a hidden-subset-sum problem with a nuisance secret S on top.

The 13 features are more than the 6 columns, and N = 38 is large. I suspect those parameters were chosen to break the obvious single-prime attacks.

## 2. Dead ends

**Dual lattice, one prime.** I took the kernel lattice {c : c·[A'|B'] ≡ 0 mod q}. A planted vector would have c·H = 0, which also gives c·B' = 0. The problem is that vectors with c·H ≠ 0 and c·H·E ≡ 0 are just as short.

- The shortest vectors of the lattice have norm about 56.
- The planted sublattice (c·A' ≡ 0 and c·H = 0) has Gaussian-heuristic length about 63.
- There is no gap. A simulation with known H confirmed it: LLL-reduced vectors had |c·H| ≈ 6.6·|c|, which is random-like.

**Dual lattice, common rows across primes.** Each extra prime adds 44 constraints but costs 12 common rows, so the ratio gets worse. The best case, 2 primes, was still about 3.6× off.

**Primal lattice, one prime.** The planted vectors H·x need x ∈ colspace(E). Because K = 13 > C = 6, those vectors have norm about 2400, against a Gaussian-heuristic length of about 1130. They are buried.

## 3. The idea that worked

Drop the common-rows restriction. Work in Z^144 with one coordinate per row label t. For each prime q, require

> x restricted to the 132 rows present in q lies in colspace([A'_q | B'_q]) mod q.

Omitted rows add no constraint for that prime, so there is no common-row penalty.

- Each prime adds 88 independent congruences. The lattice has rank 144 and determinant q^(88p) after p primes.
- Generic shortest vectors have norm about 2.9·q^(0.61p).
- The planted vectors are H·y with y ∈ ⋂_q colspace(E_q). That lattice has determinant q^(7p), so |y| ≈ q^(0.54p) and |Hy| ≈ 19·q^(0.54p).
- The planted vectors are shorter than generic ones as soon as 0.073·p·ln q > ln 6.6, i.e. for p ≥ 3. With all 12 primes the gap is roughly 300×, which is more than LLL's approximation factor.

So the first 13 LLL vectors span colspace(H), even though S and E were never recovered.

### Building the lattice

I build the lattice one prime at a time. For prime q:

1. Compute the left kernel M_q of T_q = [A'|B']. It has 88 vectors over the 132 present rows, and the constraint is `M_q·x|_{P_q} ≡ 0`.
2. Embed M_q into 144 columns, with zeros on the omitted rows.
3. With the current basis B, solve `(M_q·Bᵀ)·λᵀ ≡ 0 mod q`. The solutions form a 56-dimensional space, which I put into RREF.
4. The new basis is Λ·B, where Λ is the RREF rows plus `q·e_j` for the non-pivot columns. Then I LLL-reduce it.

Log2 of the basis norms (13th and 14th shortest) as primes accumulate:

| Primes | 13th | 14th |
|---|---|---|
| 1 | 12.4 | 12.4 |
| 2 | 13.0 | 13.0 |
| 6 | 51.9 | 51.9 |
| 7 | 53.9 | 59.2 |
| 12 | 88.9 | 99.7 |

The gap opens at the 7th prime, which is a bit later than the p ≥ 3 estimate, and widens to about 2^11 by the end.

## 4. Recovering H

The 13 short vectors are H·y for a sparse lattice of y, so they have huge entries. To get H itself I saturate them: compute Z^144 ∩ span_Q(X) by taking the integer kernel twice, using LLL on `[I | M·Xᵀ]` with M = 2^400. Then I LLL-reduce the result.

The reduced basis is H:

```
norm 16.1  16.1  16.8  17.2  17.2  17.7   (max entry 2)  -> z_0..z_5
norm 22.9  24.1  22.6  24.3  23.6  23.7   (max entry 4)  -> z_i * z_{i+1}
norm 36.3                                  (max entry 8)  -> z0*z2*z4
```

The six vectors with max entry 2 are the strains, each up to a sign. The sign ambiguity is why the generator uses `canonical_strain`, and the sort handles the unknown order.

## 5. Recovering the S matrices

With H known, each prime is a plain linear system mod q:

```
[A' | H_{P_q}] · [S ; E] = B'     (132 × 51 unknowns, 6 right-hand sides)
```

I RREF the 132×57 augmented matrix. The pivots land exactly on the first 51 columns, so the system is consistent and the solution is unique. The top 38 rows of the result are S_q.

## 6. Decryption

I derive the key exactly as `cordyceps.py` does, from the 12 S matrices and the six canonical strains (sorted). The HMAC then verifies, and the SHAKE stream decrypts the flag:

```
tag ok: True
BYPASS{the_infection_outlived_the_network_bb44fd920c4bb893a5893dbd70065310}
```

## Solve code (core parts)

```python
# 1. CRT lattice, one prime at a time (python-flint)
for q, rows in captures:
    ts, T = build_T(rows, q)               # rows sorted by t, entries a/g and b/g
    K = left_kernel(T, q)                  # 88 vectors over the present rows
    Mfull = embed(K, ts, D=144)            # zero columns for omitted rows
    G = Mfull * (B mod q).transpose()
    lam = G.nullspace()                    # 56-dim
    R = rref(lam)                          # rows with pivots
    Lam = R + [q*e_j for j in non_pivots]  # 144 x 144 basis
    B = (Lam * B).lll()

# 2. saturate the 13 shortest vectors
X = sorted(B, key=norm)[:13]
K = int_kernel(X)        # LLL on [I | 2^400 * X^T], keep rows with zero tail
Sat = int_kernel(K)      # rank 13, reduce with LLL -> H

# 3. strains = the six vectors with max|entry| <= 2, sign-canonicalised
# 4. per prime: rref [A' | Sat[:,t] | B'] mod q -> S_q = R[0:38, 51:57]
# 5. key = sha256(b"CORDYCEPS/2\0" + json.dumps([matrices, sorted(strains)], separators=(",",":")))
#    verify HMAC, XOR ciphertext with shake_256(b"radio\0" + key + nonce)
```
