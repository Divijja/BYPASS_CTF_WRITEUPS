# The Reservoir Crossing (100 pts)

Author: jasuskixd
Flag: `BYPASS_CTF{c4rry_7h3_w319h7_70937h3r}`

> A small group of survivors attempted to cross a flooded reservoir with a limited supply of food and fuel. Their route register contains several plans, measurements and conflicting schedules. Determine which plans could actually have worked, and the register may reveal why the group never reached its destination.

The file is one big JSON object with two parts. The `register` holds three small optimisation problems. The `notebook` holds 21 encrypted pages along with the rules for decrypting them. You solve the register to get a token, the token opens page 1, and every page's answer opens the next. Page 21 has the flag.

## Part 1: the register

The token is the SHA-256 of the three results written as compact JSON. Every problem is small enough to solve exactly, so I skipped heuristics.

**Fuel route.** It's a directed graph with time and fuel on every edge, a fuel budget of 40, and four portal nodes. You can jump between portals at most once, for 4 time and no fuel. Minimise `[time, fuel, portal used]` lexicographically. I ran Dijkstra over states `(node, fuel used, portal used yet)`. The best route takes 17 time and 5 fuel, and it doesn't use the portal at all: `[17, 5, 0]`.

**Dispatch jobs.** One worker, twelve optional jobs, each with a duration, deadline and profit. Maximise profit, then minimise finish time, then take the smallest job mask. With 12 jobs there are only 4,096 subsets. A subset is feasible exactly when running it in deadline order meets every deadline, so I checked them all: `[250, 30, 3821]`.

**Relief assignment.** Assign 8 missions to 8 couriers with exactly 2 matches where both sides are in group 0, at minimum cost, with the smallest assignment vector breaking ties. 8! is 40,320, so I brute-forced it: `[72, [3,0,4,6,7,2,5,1]]`.

```
token = sha256('[[17,5,0],[250,30,3821],[72,[3,0,4,6,7,2,5,1]]]')
      = 118b96c7e5f9b1decd189f4e6955a19baffb89e48e04ab35275c3614cf02c3ab
```

Each page includes the SHA-256 of its plaintext, so I knew the register answers were right as soon as page 1 decrypted cleanly.

## Part 2: the notebook

The rule is given in the file:

```
key       = SHA256(prev_answer || salt)
keystream = HMAC-SHA256(key, u16be(n) || u32be(0)) || HMAC-SHA256(key, u16be(n) || u32be(1)) || ...
plaintext = zlib_inflate(base64(body) XOR keystream)
```

For page 1, `prev_answer` is the token. After that it's the exact canonical answer string from the page before, with no trailing newline. Each puzzle page is JSON with a `description`, which states the rules and the exact answer format, and a list of `evidence` files.

The pages don't name their puzzles, so my script picks a solver by matching the description text against a small lookup table. That's the `ALIAS` table in the solver.

### The 20 puzzles

| # | Puzzle | What I did |
|---|---|---|
| 1 | Curfew network routing | Label-setting Dijkstra over (node, checkpoint progress, voucher, last colour, colours used) with Pareto pruning on time, energy and risk. Heap order (toll, time, path) gives the tie-break directly. |
| 2 | Fixed-point sensor | Numpy brute force over every starting state (details below). |
| 3 | Nonogram with erased runs | Generate every legal pattern for each row and column, then CP-SAT table constraints plus the quadrant and diagonal sums. |
| 4 | Shared-rig crew dispatch | Two jobs per crew, with rig time windows that can't overlap. Branch and bound with a memoised lower bound, lexicographic tie-break. |
| 5 | Killer Latin square | CP-SAT: all-different rows and columns, cage sums, givens. |
| 6 | Hidden dendrogram | Take the most common of the seven replicates for each pair, then merge clusters by increasing height. |
| 7 | Pipe flow | Min-cost flow from node 0 to the last node with OR-Tools. |
| 8 | Twofold inventory | Meet-in-the-middle on (mass, flux, class counts). |
| 9 | Signature matching vault | Learn the column transform (±column + offset) from the calibration pairs, then match left to right. |
| 10 | Coupled placement (QAP) | Branch and bound using the placement cost as a lower bound. |
| 11 | Sealed cargo | Bin packing with incompatible pairs. Increase the bin count until it fits, generating subsets in canonical order. |
| 12 | Balanced severance | Minimum cut with quotas. The sizes are small, so I checked every left set containing vertex 0. |
| 13 | Polygon triangulation | Interval DP over the 56-gon (details below). |
| 14 | Weighted syntax | Weighted CKY parse, keeping the best serialised tree for each span. |
| 15 | Threefold budget | 3-D knapsack with CP-SAT: find the optimum, then fix items one at a time in ID order for the lexicographic answer. |
| 16 | Mixed radix | Work out the digit order from the probes, then rebuild the number. |
| 17 | Reversible VM | Recover the opcode table, then run the program backwards (details below). |
| 18 | Discrete filter | Fit the filter and invert it (details below). |
| 19 | Constant-acceleration track | Try every (velocity, acceleration) per axis that lands on a frame 1 detection, then keep the track present in every frame. |
| 20 | Job shop | Raise the makespan bound until DFS finds a schedule, with dead states memoised. The first schedule found is the lexicographically smallest. |

### The ones that needed more thought

**Fixed-point sensor (page 2).** An object follows `v += impulse − floor(x/d); x += v` over 136 ticks, starting from an unknown position, velocity and divisor `d`. A sensor reads `gain·x[t+k] + bias` with an unknown clock shift `k`, and a few readings are corrupted. Plain Python would be too slow here. I simulated every `(x0, v0)` pair at once as numpy arrays, one pass per divisor, and kept only states that hit the trusted final position and velocity. For each survivor I tried every clock shift and gain, and voted the bias from `reading − gain·x`. Exactly one combination left precisely the stated number of bad readings.

**Polygon triangulation (page 13).** This is the classic O(n³) interval DP, except the tie-break is on the sorted list of diagonals, not just the cost. So each interval stores a pair (cost, sorted diagonals), and Python's tuple comparison takes care of the rest.

**Reversible VM (page 17).** There's a register machine with seven unknown opcode bytes and seven possible operations: XOR, ADD, ROL, SWAP, MIX, MUL by (b|1), and XORMIX. The machine's output registers also come out in an unknown order. I tried all 5,040 opcode assignments against the calibration traces. For each one I simulated the trace and, for each exported slot, kept the registers that could have produced it. Only one assignment leaves exactly one candidate per slot, which recovers the opcode table and the export permutation together. After that I un-permuted the terminal state and ran the main program backwards, using each operation's inverse.

**Discrete filter (page 18).** Output follows `y_t = x_t + Σ c_i·x_(t−i) + b` with a 9-tap integer kernel. Some calibration trials are faulty, so I used RANSAC: solve exactly on random subsets with fractions, keep integer solutions within the bounds, and accept the one that disagrees with exactly the stated number of trials. The recording itself is rotated by an unknown amount. I tried every rotation, ran the inverse filter from the given history, and kept the only output that was printable and passed the CRC.

## Flag

Page 21 decrypts to:

```
BYPASS_CTF{c4rry_7h3_w319h7_70937h3r}
```

## Running the solver

Everything is in `reservoir_solve.py`: the register solvers, the notebook decryption, and the 20 puzzle solvers.

```
pip install numpy ortools
python3 reservoir_solve.py The_Reservoir_Crossing.txt
```

It runs in about 7 seconds and writes each page's evidence to `./work_reservoir/`.
