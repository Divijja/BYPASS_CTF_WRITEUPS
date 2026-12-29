# Jackson Gatekeeper (100 pts)

**Author:** jasuskixd
**Flag:** `BYPASS_CTF{7h3_l47ch_k3p7_175_pr0m153}`

> The control unit from Jackson's old gate has stopped responding to its operators. Its surviving diagnostics include examples of the controller interpreting unfamiliar instructions. Tommy believes the device stored more than the usual entry and exit records; restoring its intended program behavior may reveal what it remembered.

The challenge is two layers deep: a custom VM whose opcodes have to be reverse engineered from examples, and then a 20-stage chain of puzzles, each one unlocking the next.

## 1. First look

`Jackson_Gatekeeper.bin` is 223,083 bytes and is not a native executable:

```
offset 0    magic "JGATE4\0"
offset 7    uint32 LE: length of the JSON that follows
offset 11   JSON (modules, calibration, encrypted "notebook")
11 + len    7200 bytes of bytecode
```

So this is a custom stack machine described entirely as data: 8 registers, 16-bit values, 3-byte instructions (1 opcode byte + 16-bit little-endian argument).

## 2. Stage 1: recovering the opcode map

The twist is that the JSON describes 5 **modules**, and each module shuffles which byte value means which operation. The JSON also ships **calibration traces** — `(instruction, state before, state after)` triples — for every opcode byte used in that module.

For every opcode byte I tried every candidate operation (`PUSH, LOAD, SAVE, ADD, SUB, XOR, AND, OR, MUL, ROT, DUP, SWAP, DROP, NEG, SELECT, JNZ`) against its calibration traces and kept only the ones that reproduced every example. That narrows each byte to a small candidate set, and knocking out operations already pinned to other bytes in the same module resolves the rest:

```python
def step(op, a, s, r, pc):
    s = list(s); r = list(r); np = pc + 1
    if op == 'PUSH': s.append(a)
    elif op == 'ADD':
        b = s.pop(); x = s.pop(); s.append((x + b) & 65535)
    elif op == 'JNZ':
        if s.pop(): np = a
    ...
    return s, r, np

for o, t in calibration_by_opcode.items():
    candidates[o] = {name for name in possible_ops
                      if step(name, t['word'][1], *t['before']) == t['after']}
```

With the mapping solved, I ran all 20 programs and took SHA-256 of the list of final `[stack, registers, pc]` states (compact JSON, one entry per program):

```
36a03859e1ba77603d20912c10459768954a942d8751f89c2588959d49616e21
```

That string is the key to a locked "notebook" embedded in the same JSON.

## 3. Stage 2: the notebook chain

Each notebook page is encrypted with the previous answer:

```python
key       = SHA256(previous_answer.encode() + salt)
keystream = HMAC-SHA256(key, uint16_be(page_number) || uint32_be(counter))  # counter = 0,1,2,...
plaintext = zlib.inflate(ciphertext XOR keystream)
assert SHA256(plaintext) == page['sha256']
```

Page 1 decrypts with the VM token above. Every page after that is itself a small reverse-engineering puzzle (a new VM, a hidden instruction encoding, a noisy sensor, etc.), and its **canonical answer** is the key for the next page. A wrong answer fails immediately at either the zlib inflate or the page hash check, so every step is self-checking.

| Page | Puzzle | Approach |
|---|---|---|
| 1 | 20-register VM, 7 unknown opcodes, hidden register export order | brute force all 5040 opcode maps against the traces, then run the program backwards from the exported terminal state |
| 2 | 11-state Mealy machine, second output channel is noisy | trust the first output channel, pick next states by majority vote over all traces, confirm with terminal state + CRC32 |
| 3 | VM with an unknown 3-byte instruction packing/XOR mask | recover field order and per-field XOR mask by majority vote over fixtures, then solve opcodes as in page 1 |
| 4 | 6×6 integer grid, 7 deliberately bad sensor readings | integer linear program (`scipy.optimize.milp`) over row/column totals and the noisy linear readings, with a slack variable per reading |
| 5 | hidden 25-node adjacency graph, noisy probes | match node labels by majority vote, solve each row of the adjacency matrix with `milp`, check symmetry |
| 6 | unknown 8-bit substitution built from degree-2 Boolean functions | fit the 37 ANF coefficients per output bit over GF(2) using random subsets of samples, keep the best-scoring fit, invert the table |
| 7 | postfix calculator, 6 unknown operators | brute force all 720 operator assignments, pick the one matching every calibration expression |
| 8 | minimum-cost 4-colouring of a 21-node interference graph | branch-and-bound search with a lower-bound prune, lexicographically smallest optimum |
| 9 | recover an input sequence from an output sequence | invert the `(state, input) -> (output, next_state)` table directly |
| 10 | `state = a*state + b*input (mod 65537)`, unknown a, b | solve a, b from two probes, replay the program in reverse |
| 11 | `cell[i] += c * cell[j]**2`, exact integers | apply every operation in reverse order, subtracting instead of adding |
| 12 | 32-bit permutation + XOR mask, noisy probe pairs | build a bit-agreement matrix, solve the assignment with `scipy.optimize.linear_sum_assignment` |
| 13 | unknown affine maps mod 65537, one per label | two points per label fix the map, then invert it along the program |
| 14 | 16-bit VM, 7 unknown opcodes | permutation search over the opcode names, run the program backwards |
| 15 | conditional byte VM with unknown moduli (3,5,7,11) | 24 possible assignments, check against traces, run backwards |
| 16 | fixed-point motion sensor, 6 corrupted readings | replay the motion equations backwards from the final position over every candidate divisor/velocity, then recover the sensor's clock shift, gain and bias by majority vote |
| 17 | two instrument calibrations, one of them a decoy model | random exact linear solves over small row subsets; the model that explains the *most* rows of instrument A is the wrong one — the genuine model has fewer matches on A but also explains instrument B |
| 18 | reversible 1D cellular automaton, width 47 | try all 256 rule numbers and both rotation directions on the calibration traces, then rewind 3612 steps |
| 19 | weighted context-free grammar parse | CYK-style dynamic programming, minimum cost then lexicographically smallest terminal |
| 20 | final VM with an unknown 4-byte instruction packing | recover the packing/mask by majority vote, solve the opcode permutation, rewind to the terminal plaintext |

Page 21 is the plaintext flag.

### A couple of gotchas

- **Page 16:** whether a sensor "tick" is 0- or 1-indexed is ambiguous from the fixtures alone — both values pass the local checks. I kept whichever one successfully decrypted page 17.
- **Page 17:** the linear model that fits the *most* rows of instrument A is a decoy; the real model is slightly worse on A but is the only one that also fits instrument B within its stated fault budget.
- **Page 19:** the grammar's leaf notation is ambiguous (several ways to print a terminal); only one of them produces a string that actually decrypts page 20.

## Takeaways

- The whole challenge is really one trick — "recover an unknown byte-to-operation mapping from examples, then run the program forwards or backwards" — repeated 22 times with the state space, noise model and encoding changed each time.
- Always validate against something external to the puzzle itself (a CRC32, a stated SHA-256, or "does the next page actually decrypt") rather than trusting that a locally-consistent answer is the right one — several pages have more than one solution that satisfies the puzzle's own stated checks.
- Reversing a program from its *final* state instead of its initial one is usually just as easy once the instruction semantics are known, and it's the only option when only the terminal state is exported.
