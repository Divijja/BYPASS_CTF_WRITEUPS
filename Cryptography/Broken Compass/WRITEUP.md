# The Broken Compass: Write-up

BYPASS CTF · 150 points · Challenge author: 4N5H-007

**Flag:** `BYPASS_CTF{IT_WAS_TURNING_GRILLE_CIPHER_007}`

## Files

- `WRITEUP.md`: this write-up.
- `solve.py`: the solver, from stencil reconstruction to all three decoded messages.
- `The_Broken_Compass.html`: the original challenge file, unchanged.

Run from inside this folder with `python3 solve.py` (standard library only).

## Overview

The challenge is a single offline HTML file with a journal and two compass dials, a stencil workbench with seven fragments, and three 20×20 ciphertext grids. The journal points to a turning grille cipher. The pieces, cell states, edge marks and grids are all in a JSON block with the id `puzzle-data`, so I solved it with a script.

## Step 1: Rebuilding the stencil

The seven pieces total exactly 400 cells, so they tile the 20×20 frame with no gaps. My backtracking solver fills the first empty cell, trying every unused piece in all four rotations, under these rules:

- Touching edges must carry the same press mark.
- Frame edges (`F`) must lie on the border, and nothing else may.
- The copper rivet must be at the upper-left corner.

There is exactly one solution.

## Step 2: Repairing the scars

25 cells are marked `?`. A turning grille opens every position exactly once over four quarter-turns, so each group of four rotationally linked cells has exactly one hole. No group has more than one scar. If the other three cells include a hole, the scar is metal; otherwise it is a hole.

## Step 3: Picking the true dial

The first message is read in a row snake starting at the northwest.

- **WREN** (start east, clockwise) gives a clean message beginning `CHECK/EMBER-27/`.
- **MOTH** (start west, counterclockwise) gives the same chunks in the wrong order.

So WREN is the true dial.

## Step 4: Following the chain

Each message explains how to read the next one.

| Message | Lift order | Reading path |
| --- | --- | --- |
| EMBER | E, S, W, N | Row snake from the northwest |
| QUARRY | W, N, E, S | Column snake from the southeast, moving west, first column upward |
| CACHE | S, E, N, W | Clockwise spiral inward from the northwest |

## Step 5: Assembling the flag

The third message gives four word strips, joined with underscores in north, east, south, west order:

| North | East | South | West |
| --- | --- | --- | --- |
| `IT_WAS` | `TURNING_GRILLE` | `CIPHER` | `007` |

The `GATE`, `RADIO` and `TUNNEL` strings are decoys that the message itself warns about.
