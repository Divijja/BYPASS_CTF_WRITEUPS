# Firefly Archive — Writeup

**Category:** Crypto / Math · **Points:** 200 · **Author:** jasuskixd

> Deep inside an abandoned FEDRA research facility, the Fireflies discovered two encrypted archives documenting the same Cordyceps mutation. Something changed between the recordings. Hidden within their disagreement lies the last surviving secret.

**Flag:** `BYPASS_CTF{second_order_descent_7497eb5d25611640406119fd7a02f154}`

## Files

```
challenge/            original challenge files (challenge.py, jet_spec.py, instance.json)
solve.py              full solver: python solve.py challenge   (~45 s, needs sympy)
```

## What the generator does

All arithmetic happens in `K = F_p[i]` (that is, `F_{p^2}`), where `p = 2^31 − 1`.

1. **Geometry.** Three pairs of complex-conjugate lines plus one rational line give 7 lines. Their pairwise intersections give **21 points**.
2. **Jets.** At every point there is a 2-jet `γ(t) = (x + t, y + s·t + c·t²)`. Archives A and B use the **same slope `s`** but **different curvature `c`**.
3. **Encoding.** Each archive is a linear functional on polynomials of degree ≤ 25:

   `L(f) = Σ_points  w0·f(γ(0)) + w1·[t¹] f(γ(t)) + w2·[t²] f(γ(t))`

   The archive stores the moments `L(x^a y^b)`, scaled by multinomial coefficients and shuffled. Galois symmetric weights make every moment land in `F_p`.
4. **The switch.** `vellum` encodes the A-jets as given. `glass` encodes the B-jets after a chart change `φ = left ∘ σ ∘ right`, where `σ` is the standard quadratic Cremona map `(X:Y:Z) → (YZ:XZ:XY)` and `left`/`right` are random rational 3×3 matrices.
5. **Seal.** The key is `SHA256(sorted (x, y, c_B − c_A) for all 21 points)`, with `c_B` taken back in A's chart. The flag is XORed with SHAKE256(key), and an HMAC is attached.

So we need every point plus the curvature difference, measured in a single chart.

## Solution

### Step 1: Decompose each archive (multi-point Prony / moment matrix)

* Undo the multinomial scaling to get `L(x^a y^b)`.
* Build the moment (Hankel) matrix `H[m, n] = L(m·n)` over monomials of degree ≤ 12. Its rank is **63 = 21 points × 3**, because each jet is a length-3 curvilinear scheme.
* Pick 63 independent monomials `B` and form the multiplication operators
  `M_x = H_BB⁻¹ · H_{B, xB}` and `M_y = H_BB⁻¹ · H_{B, yB}` over `F_p`.
* Take the characteristic polynomial of `M_x` (Hessenberg reduction mod p) and factor it over `F_p`. Quadratic factors split in `F_{p^2}` by `√disc = i·√(−disc)`, which works because `p ≡ 3 (mod 4)`. This gives **21 x-coordinates, each with multiplicity 3**.
* For each root `x0`, set `N = M_x − x0`. On `ker N³`, the local algebra is `K[t]/t³` with `x = x0 + t`, so

  `M_y = y0 + s·N + c·N²`

  Solving that 3-term relation on a cyclic vector gives `y0`, the slope `s` and the curvature `c`.

The output is 21 jets for `vellum` (chart A) and 21 jets for `glass` (B, in the switched chart).

### Step 2: Undo the chart change

* In `vellum`, find the **7 lines** that each pass through 6 points.
* `φ` sends those lines to **conics** through its 3 base points. In `glass`, find the **7 conics** that each pass through 6 points by brute force: a conic through 5 points, then check whether a 6th lies on it.
* Every point is the intersection of 2 lines (or 2 conics), so a bijection between lines and conics fixes the bijection between points. Out of 7! choices, keep only those that commute with complex conjugation.
* For each surviving candidate, fit the **inverse quadratic map** `F : glass → vellum`. Each point gives the linear equations `F1 − x·F3 = 0` and `F2 − y·F3 = 0`, for 18 unknowns over the monomials `(x², xy, y², x, y, 1)`. Exactly one candidate has a 1-dimensional solution space.

### Step 3: Pull back and decrypt

* Push every glass jet through `F`, using the challenge's own `transform_quadratic_jet` with `F` as its 3×6 matrix. The points land exactly on the vellum points, and **every slope agrees**. Only the curvatures differ: that is the "disagreement".
* Records `(x, y, c_B − c_A)` → `key_for` → the HMAC verifies → XOR with the SHAKE256 pad:

```
[*] decomposing vellum ...
rank 63
roots 21 {3}
[*] decomposing glass ...
rank 63
roots 21 {3}
lines 7 [6, 6, 6, 6, 6, 6, 6]
conics 7 [6, 6, 6, 6, 6, 6, 6]
found map for perm (3, 2, 4, 0, 6, 1, 5)
slopes agree: True
mac ok: True
b'BYPASS_CTF{second_order_descent_7497eb5d25611640406119fd7a02f154}'
```

## Why the flag name fits

The weights and conjugate geometry make every moment rational. This is **Galois descent**, and the generator even raises `archive failed Galois descent` when it fails. The secret sits in the **second-order** term (curvature), because the first-order data (slopes) is identical in both archives.
