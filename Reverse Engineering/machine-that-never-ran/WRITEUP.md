# The Machine That Never Ran

**Points:** 250 | **Author:** devjr | **Category:** Reverse engineering

**Flag:** `BYPASS_CTF{the_machine_that_never_ran_remembers_who_moved_first}`

## First look

The attachment is a static, stripped x86-64 ELF (clang 22, about 26 KB). Running it gives:

```
The tray was set up and never wound. Starting positions:

000231
223222
12032.
223123
3033.0

The plunger strikes cell (2,0) on its marked face, once per turn.
Wind the spring 7 turns and let it run down.
Enter the resting tray: 5 lines of 6 characters (keep '.' for empty cells).
```

So each digit is a part's orientation (0-3), and I need the tray after 7 turns. The program
doesn't say what the parts are or which face is marked, so I went to the disassembly:

```
objdump -d -M intel --no-show-raw-insn the-machine
```

## main (0x1002dd0)

`main` does the following:

1. Copies 30 ints from `0x1000330` to `0x10085b0`. This is the starting tray.
2. Prints the tray, using row strings from the pointer table at `0x10003b0` to place the dots.
3. Seven times over (unrolled by the compiler), zeroes a second 30-int array at `0x1008630`
   and calls `0x1003780` with `(2, 0, 3, 0, 0, 0)`.
4. Renders the final tray, reads 5 lines and compares them.
5. Hashes my input and uses the hash to decrypt the flag.

The row strings are the part types that the program never prints:

```
XLBBXX
XBLLBX
XLXXF.
FXBBFL
XFFX.B
```

The call arguments give the plunger: row 2, column 0, face **3**.

## The step function (0x1003780)

This is a recursive function: `step(row, col, face, parent_row, parent_col, has_parent)`.

**Directions.** The tables at `0x1000200` (`-1,0,1,0`) and `0x1000240` (`0,1,0,-1`) give
0=N, 1=E, 2=S, 3=W. The plunger therefore hits (2,0) from the west.

**Parts.** The jump table at `0x1000270`, indexed by `letter - 'B'`, selects the faces each part
joins at orientation 0:

| Part | Faces | Shape |
|------|-------|-------|
| `B` | N, E | bend |
| `L` | N, S | straight |
| `F` | W, N, E | fork |
| `X` | N, E, S, W | cross |

At orientation `s`, every face becomes `(face + s) % 4`.

**What happens when a part is pushed:**

1. Stop if the cell is off the tray or empty, or if the part has no open face on the pushed side.
2. Stop if the part has already moved twice this turn (the array at `0x1008630` counts moves).
3. Check whether the part is *meshed*: has any orthogonal neighbour, **other than the one that
   pushed it**, already moved this turn?
4. Rotate it. The code is `state = (state + 1 + 2*flag) & 3`, where `flag` is set if the part is
   meshed or this is its second move. So it turns **+1** normally and **+3** (one step backwards)
   otherwise.
5. Pass the push on through its other open faces, depth first, in the order `face+1`, `face+2`,
   `face+3`.

Three details matter when reimplementing this:

- The open faces are computed **before** the part rotates, and the old ones are used for the output.
- The traversal is depth first and the move counters are shared, so the order of the outputs
  changes the result. A breadth-first version is a different machine.
- The part that pushed doesn't count as a meshed neighbour, but every other moved neighbour does.

The move counters reset every turn, while the orientations carry over.

## Simulating it

[`solve.py`](solve.py) reads the parts and starting tray from the binary and runs the 7 turns:

```
start    turn 1   turn 2   turn 3   turn 4   turn 5   turn 6   turn 7
000231   033331   000331   100331   200331   300331   000331   100331
223222   223322   201132   301132   001132   101132   201132   301132
12032.   10303.   12303.   22303.   32303.   02303.   12303.   22303.
223123   020010   222210   222210   222210   222210   222210   222210
3033.0   3010.0   3010.0   3010.0   3010.0   3010.0   3010.0   3010.0
```

The tray settles into a 4-turn cycle from turn 2, so turn 7 is the same as turn 3.

## Flag decryption

The flag isn't stored in plain text:

- **Key:** 64-bit FNV-1a over the five input rows joined with `\n` (0 is replaced by 1).
- **Keystream:** xorshift64 with shifts 13, 7, 17, taking the low byte of each output.
- **Ciphertext:** 64 bytes at `0x10003e0`.

The program also checks that the result starts with `BYPASS_CTF{`. Since the key comes from the
tray, patching out the comparison only produces garbage; the correct tray is needed. I
reimplemented the decryption in the solver, so it recovers the flag without running the binary.

## Checking against the real program

Entering the resting tray

```
100331
301132
22303.
222210
3010.0
```

makes the binary print:

```
BYPASS_CTF{the_machine_that_never_ran_remembers_who_moved_first}
```

The flag sums up the trick: which way a part turns depends on who moved first.

## Files

- `solve.py` - simulator and flag decryptor (Python 3, no dependencies)
- `verify.sh` - pipes the solver's tray into the real binary (Linux or WSL)
- `step_function.asm` - disassembly of the step function
- `solver_output.txt` - tray after every turn, plus the flag
- `resting_tray.txt` - the answer tray
- `flag.txt` - the flag
- `the-machine` - the original challenge binary
