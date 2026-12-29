# Obelisk (pwn, 100 pts)

**Author:** devjr
**Prompt:** "It executes the program you send it, one instruction at a time. The flag is at `/flag.txt` on the server."
**Target:** `nc 20.207.193.56 9104`

## Files

The handout gave four files:

- `obelisk` — the service binary, x86-64 PIE, full RELRO, stripped
- `libc.so.6`
- `ld-linux-x86-64.so.2`
- `README.txt`

The README said the service reads a 4-byte little-endian length, then that many bytes, as a "program," and executes it. No other documentation — the bytecode format itself is the challenge.

## Recon

Static analysis with `objdump`/`readelf` (no decompiler, no `gdb`/`r2` available in my environment, so this was done by hand from the disassembly):

- `readelf -h`/`-d` confirmed PIE + full RELRO. `readelf -l` showed the `GNU_RELRO` segment covers exactly `0x3d38`–`0x4000`, i.e. the `.got` but **not** `.data` (`0x4000`–`0x4010`) or `.bss` (`0x4020`+). So the GOT is read-only, but the VM's own working memory in `.bss` is writable — that's the attack surface, not the GOT.
- `main()` reads the whole program up front (length-prefixed), prints `"obelisk online.\n"`, calls `run_vm()` once, then always prints `"halt.\n"` and exits. No loop — one program per connection.
- Before all that, `main()` calls `alarm(60)` — a 60s watchdog — and sets up a `seccomp` filter.

### Seccomp policy

Decoding the `seccomp_rule_add` calls directly from the disassembly (`ctx, SCMP_ACT_ALLOW, syscall_num, arg_cnt=0` for each), the allow-list is:

```
read, write, open, openat, close, lseek, fstat, newfstatat,
mmap, munmap, brk, exit, exit_group, rt_sigreturn
```

Every rule has `arg_cnt = 0`, meaning **no argument filtering at all** — these are blanket allows regardless of fd/path/flags. Notably **no `execve`**, so a `system("/bin/sh")`-style win is off the table. The intended path is clearly a raw `open`+`read`+`write` syscall chain to exfiltrate `/flag.txt` directly.

## Reverse-engineering the VM

The dispatch loop reads 4-byte instructions `[opcode, arg1, arg2, arg3]`. The opcode byte is obfuscated: `raw_byte XOR 0x5a` gives a case index `0..11`, which indexes a 12-entry jump table in `.rodata`. Working through all 12 handlers by hand gave:

| op | name | effect |
|----|------|--------|
| 0 | `HALT` | stop execution |
| 1 | `OBJ` | create a type-1 ("inline") object in slot `idx`, with a **fully attacker-controlled fake size** taken from a register |
| 2 | `ALLOC` | `malloc` a type-2 object, size clamped to `1..0x2000` |
| 3 | `WR` | write a qword into a type-1 object's inline buffer at `offset` |
| 4 | `RD` | read a qword from a type-1 object's inline buffer at `offset` |
| 5 | `WRB` | write a qword into a type-2 (malloc'd) buffer, pointer-integrity checked |
| 6 | `RDB` | read qword from type-2 buffer, same check |
| 7 | `META` | read a raw header field (type, size, raw ptr, encoded ptr) by index |
| 8 | `FREE` | `free()` a type-2 object's raw pointer, **no integrity check** |
| 9 | `LDIMM` | load a 64-bit immediate into a register (12-byte instruction) |
| 10 | `OUT` | write 8 bytes of a register to fd 1 |
| 11 | `IN` | read 8 bytes from fd 0 into a register |

There are 8 registers and an object table of 12 slots × 96 bytes in `.bss`. Each slot header: `+0x00` type, `+0x08` size, `+0x10` raw pointer (type-2 only), `+0x18` XOR-encoded pointer (`rawptr ^ secret`, secret pulled from `/dev/urandom` at startup). Type-1 objects additionally get a fixed 0x40-byte inline buffer at `header+0x20`.

**The bug:** `OBJ` lets you set a type-1 object's `size` field to *any* 64-bit value you want — it's just copied from a register, never validated against the real 0x40-byte buffer. `WR`/`RD` on a type-1 object compute the effective address as `pie_base + object_table_base + idx*0x60 + 0x20 + offset_register`, and only check `offset + 8 <= fake_size`. Set `fake_size = 0xFFFFFFFFFFFFFFFF` and that check is permanently satisfied.

That's a **universal, PIE-relative arbitrary read/write primitive**, no leak required to use it relative to the binary's own load address — and once I know the load address as a number, it's arbitrary-anywhere.

Important wrinkle: there's no jump/branch opcode, so the VM itself isn't Turing-complete — but `IN`/`OUT` do live syscalls *during* the single pass through the program (the whole program is read up front, but each `IN`/`OUT` instruction does its own blocking read/write on the actual connection as it executes). That makes the exploit fully interactive even though the "program" is just a straight-line instruction list: I can leak a value, send back something I computed from it, and have a later instruction in the same program act on it.

## Exploit plan

### 1. Leak PIE base — no chicken-and-egg

`.data` contains `__dso_handle`, and its `R_X86_64_RELATIVE` relocation has an addend equal to its own offset — so at runtime its value is exactly `pie_base + its_own_offset`. Reading it with the OOB primitive gives `pie_base` directly, with nothing needed beforehand.

### 2. Leak libc base

Full RELRO only blocks *writes* to the GOT, not reads. Read `free@got` (still holding the resolved address since it's called at startup) — the OOB primitive doesn't care whether it's reading `.bss`, `.data`, or `.got`, they're all just PIE-relative addresses. `libc_base = leaked_value - offset_of_free_in_shipped_libc`.

### 3. Leak a stack address

Once `libc_base` is known, I can compute the address of libc's `environ` global and read *that* with the OOB primitive (now using an absolute address instead of a PIE-relative one) — `environ` points near the top of the stack (right above `envp[]`).

All three leaks were cross-checked byte-for-byte against `/proc/pid/maps` for a locally-spawned copy of the binary — exact match, so the math was right before ever touching the remote target.

### 4. Find the return address to smash

`run_vm()`'s own saved return address on the stack is a known constant: `pie_base + 0x1b1a` (the byte right after the `call run_vm` in `main`). I don't know exactly where on the stack that slot sits relative to the `environ` leak (it depends on argv/envp layout, which can shift slightly run to run), so instead of hardcoding an offset I **scan** a window around a guessed offset: read ~65 candidate stack slots (step 8 bytes) via repeated `IN`(offset)` → `RD` → `OUT` triples, and compare each value against the known target. The one that matches is `run_vm`'s return-address slot. All sends are pipelined (fire every candidate offset first, then read back every result) so this doesn't blow the 60s `alarm()` watchdog on a slow link.

### 5. Build the ROP chain

GOT-based hijacking is out (RELRO), so the chain uses raw libc gadgets found by scanning `libc.so.6`'s `.text` for raw byte patterns (not `objdump`'s aligned disassembly — several of these start at unaligned offsets, notably there's no clean standalone `pop rdx; ret` in this libc at all):

```
pop_rdi_ret     = libc_base + 0x2a3e5   # 5f c3
pop_rsi_ret     = libc_base + 0x2be51   # 5e c3
pop_rax_ret     = libc_base + 0x45e40   # 58 c3
pop_rdx_rbx_ret = libc_base + 0x90399   # 5a 5b c3  (no plain pop rdx;ret exists)
syscall_ret     = libc_base + 0x91206   # 0f 05 c3
```

Plan: allocate a heap buffer with `ALLOC`, write `"/flag.txt\0"` into it with `WRB`, then overwrite the stack starting at the found return-address slot with a chain of raw syscalls: `open(path, O_RDONLY)` → `read(3, buf, N)` → `write(1, buf, N)` → `exit(0)`. When the VM's own trailing `HALT` causes `run_vm`'s normal `ret`, it pops the corrupted slot and jumps straight into the chain.

### Dead end: CET/SROP theory

I noticed `readelf -n` shows the shipped `libc.so.6` opts into `IBT, SHSTK` (Intel CET) while `obelisk` itself doesn't, and that `rt_sigreturn` — a classic SROP enabler, often present specifically to get around shadow-stack enforcement — is in the seccomp allow-list. That looked like a strong hint the intended solution needed SROP instead of a plain `ret` hijack. I built a minimal diagnostic (just overwrite the return slot and do one `write()` syscall) and it worked fine on the real remote server — plain `ret`-based hijacking is not blocked. `rt_sigreturn` being allowed was a red herring (or just incidental to how the binary's startup/signal handling works); CET isn't enforced here. Good to rule out early rather than spend more time on SROP machinery that wasn't needed.

## First real bug: it worked locally, died silently on remote

I stood up a local copy (direct exec, not through the loader explicitly, so the kernel resolves the binary's own embedded interpreter/libc normally) with a dummy `/flag.txt`, and the **full chain worked end-to-end locally** — leaks, scan, buffer write, ROP chain, flag printed back over the pipe.

Against the real server, every single step up through "write the chain to the stack and read back what was written" succeeded with exactly the expected values — and then **nothing**. Not even the VM's own `"halt.\n"` that `main()` prints unconditionally at the end. Total silence.

I bisected by trimming the chain down to minimal diagnostics:

- `write(1, buf, 16)` only (echo back the path string, no `open`/`read` at all) → **worked**, got the literal `/flag.txt` string back.
- `open(path, 0)` then the same `write` → **worked identically** — so `open()` isn't visibly breaking anything.
- `open(path, 0)` → `read(3, buf, 0x20)` → `write(1, buf, 0x20)` → **silence**, every time, regardless of which fd I tried reading from in a multi-candidate probe (3, 4, 5, 6, 7 back-to-back in one chain).

That last point was the key clue: if `read()` on the *wrong* fd just failed, execution should still reach the *next* candidate in the chain and eventually the final `write()`. Instead everything after the first `read()` call just vanished. That's consistent with the read **blocking** rather than failing outright — and a blocked `read()` would eventually get killed by the server's own `alarm(60)`, which from my side just looks like the connection going dead with zero output.

(I double-checked the seccomp policy wasn't silently killing `read()` based on the fd argument — every rule has `arg_cnt=0`, i.e. unconditional allow, so that wasn't it either.)

**Root cause:** the hardcoded assumption `read(3, ...)` — i.e. "the file I just opened got fd 3" — was wrong. Something else (almost certainly the accepted connection socket itself, under whatever accept-loop wrapper runs this service) was already sitting on fd 3, so my `open()` call actually returned some other, unused fd, and my `read(3, ...)` was reading from an unrelated descriptor with nothing available on it — hanging until the watchdog killed the process.

**Fix:** don't guess the fd — force it. POSIX guarantees `open()` returns the *lowest currently unused* file descriptor. So before opening the flag file, I added `close(3)` through `close(9)` to the chain (closing an already-closed fd is a harmless no-op, it just returns `-EBADF`). That frees up the low fd numbers unconditionally, so the subsequent `open()` is now **guaranteed** to return exactly `3`, regardless of what was using it before:

```
for fd in range(3, 10): close(fd)
open("/flag.txt", 0)      # guaranteed fd == 3 now
read(3, buf, 0x40)
write(1, buf, 0x40)
exit(0)
```

Reran against the real server and got the flag back immediately.

## Flag

```
BYPASS_CTF{0b3l1sk_c00k13_typ3_c0nfus10n_4bf63c49}
```

## Takeaways

- A custom VM challenge with no branch instructions can still be fully interactive if `IN`/`OUT`-style opcodes do live I/O mid-execution instead of everything being decided up front — worth checking for before assuming you need to pre-compute the whole program.
- Full RELRO kills GOT-overwrite hijacking but says nothing about *reading* the GOT, which is still a perfectly good libc-base leak.
- When a remote-only exploit fails silently right after a step that touches file descriptors, suspect fd-numbering assumptions before suspecting mitigations — a "the server deployment uses fds differently than my local test" bug produces exactly the "hangs until some timeout" signature I saw, and `close()`-ing a range of low fds before `open()` is a cheap, POSIX-guaranteed way to pin the fd you get back instead of guessing it.
- Build minimal diagnostic chains and bisect (write-only → open+write → open+read+write) rather than debugging the full chain blind — it isolated the failure to exactly one syscall in a handful of remote round-trips.
