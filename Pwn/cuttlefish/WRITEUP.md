# Cuttlefish (pwn, 100)

> A small virtual machine runs whatever program you feed it. There is no shell to pop here — read the flag out of `/flag.txt` on the server.
>
> `nc 20.207.193.56 9103`

**Flag:** `BYPASS_CTF{ink_vm_r4w_curs0r_oob_st4ck_r0p_f93cff54}`

## TL;DR

The challenge is a custom bytecode VM wrapped in a `seccomp` sandbox that blocks `execve` and basically everything except `read`/`write`/`open`/`openat`/a handful of other syscalls. The VM has two instructions (`INDREAD`/`INDWRITE`) that index into the *stack frame itself* with **no bounds checking**, giving a full relative arbitrary-read/write primitive. I used that to leak the stack, PIE and libc base addresses, then overwrote the VM function's own saved return address with a ROP chain that does a raw `openat("/flag.txt")` → `read()` → `write()` sequence, bypassing the "no shell" restriction entirely since `execve` was never needed.

## The binary

The handout shipped three files:

```
cuttlefish                   # stripped, PIE, dynamically linked x86-64 ELF
ld-linux-x86-64.so.2         # the exact loader used on the remote
libc.so.6                    # the exact libc used on the remote
```

`README.txt` even told you how to run it locally with the correct libc:

```
./ld-linux-x86-64.so.2 --library-path . ./cuttlefish
```

That's a big hint that this is a classic "leak-and-ROP" challenge rather than something requiring a 0day in the VM's dispatcher itself — they gave you the exact libc so your offsets would be reproducible.

### main()

Disassembling with `objdump -d -M intel` (I did the static analysis from Windows via MSYS2's `objdump`/`readelf`, since the binary can't execute natively on Windows — I ran it for real inside WSL), `main()`:

1. Sets up two seccomp filters via `seccomp_init`/`seccomp_rule_add`/`seccomp_load`, default action `KILL`, allow-listing only:
   `read, write, open, openat, close, lseek, fstat, newfstatat, mmap, munmap, brk, exit, exit_group, rt_sigreturn` — all added with `arg_cnt=0`, meaning **no argument filtering at all**, just "this syscall number is allowed with any arguments." Notably `execve` is not on the list, confirming "no shell to pop."
2. `malloc(0x800)` for a bytecode buffer.
3. `alarm(60)`.
4. Reads a 4-byte little-endian length header (must be in `1..0x800`), then reads exactly that many bytes into the buffer.
5. Calls `run_vm(buffer, length)`.
6. Prints `"done."` and exits.

### The VM's instruction set

`run_vm` dispatches on an opcode byte via a jump table at `.rodata+0x2004` (50 × 4-byte signed offsets). Reading the table and each handler gave me this ISA:

| Opcode | Mnemonic | Size | Semantics |
|---|---|---|---|
| `0x10` | `LOADIMM dst, imm64` | 10 | `reg[dst] = imm64` |
| `0x11` | `MOV dst, src` | 3 | `reg[dst] = reg[src]` |
| `0x12` | `ADD a, b` | 3 | `reg[a] += reg[b]` |
| `0x13` | `SUB a, b` | 3 | `reg[a] -= reg[b]` |
| `0x14` | `XOR a, b` | 3 | `reg[a] ^= reg[b]` |
| `0x20` | `MEMLOAD dst, idx` | 3 | `reg[dst] = mem[reg[idx] & 0x1f]` (bounded) |
| `0x21` | `MEMSTORE idx, src` | 3 | `mem[reg[idx] & 0x1f] = reg[src]` (bounded) |
| `0x30` | `INDREAD dst, idx` | 3 | `reg[dst] = *(frame_base + reg[idx]*8 + 0x40)` — **unbounded** |
| `0x31` | `INDWRITE idx, val` | 3 | `*(frame_base + reg[idx]*8 + 0x40) = reg[val]` — **unbounded** |
| `0x40` | `PRINT reg` | 2 | `write(1, &reg, 8)` |
| `0x41` | `READREG reg` | 2 | `read(0, &reg, 8)` (blocking, full read loop) |
| anything else | — | — | falls through to the function epilogue (acts as HALT) |

There are 8 general registers and a 32-slot `mem[]` scratch array, both living inside `run_vm`'s own stack frame. `MEMLOAD`/`MEMSTORE` mask their index with `& 0x1f`, so they're safe. **`INDREAD`/`INDWRITE` don't mask anything** — the index is a full 64-bit register value used directly as `(idx * 8) + 0x40` relative to the frame base. That's the bug: a fully controlled relative read/write over the entire stack.

### Stack layout

`run_vm`'s prologue is:

```asm
push r13
push r12
push rbp
push rbx
sub   rsp, 0x158
```

Mapping it out (frame base = `rsp` right after the `sub`):

| Offset | Content | `INDREAD`/`WRITE` idx |
|---|---|---|
| `0x00`–`0x38` | `reg[0..7]` | 0–7 |
| `0x40`–`0x140` | `mem[0..31]` | 8–39 |
| `0x148` | saved stack-canary copy | — |
| `0x158` | saved `rbx` | 35 |
| `0x160` | saved `rbp` | 36 |
| `0x168` | saved `r12` | 37 |
| `0x170` | saved `r13` | 38 |
| `0x178` | **saved return address** | 39 |

(Since the VM uses `*(frame_base + idx*8 + 0x40)`, "idx" and "offset" are related by `offset = 0x40 + idx*8` — so idx 39 lands exactly on the return address.)

I confirmed this layout empirically by spawning the binary locally under WSL, dumping `/proc/<pid>/maps`, and writing a small VM program that looped `INDREAD`+`PRINT` over a range of indices to see what came back — recognizable pointers (stack addresses, a PIE code address) at the expected offsets confirmed the map.

## Leak primitives

Three indices turned out to be exactly what I needed, all reachable with ordinary `INDREAD`:

- **idx 37** (saved `r12`) = `__libc_start_main`'s own copy of `argv`, a genuine stack address → gives me the stack.
- **idx 39** (saved return address of `run_vm`) = `main + 0x1761` (the instruction right after `call run_vm`) → gives me the PIE base.
- **idx 45** = the return address of `main` itself, back into glibc's `__libc_start_call_main` wrapper (confirmed via `objdump` on the shipped `libc.so.6` at that function) → gives me the libc base.

So three `LOADIMM`+`INDREAD`+`PRINT` triples at the start of my VM program leak everything I need to defeat ASLR, with zero need for `gdb` (which WSL didn't have anyway).

## Building the write primitive

To get arbitrary values onto the stack, I used a tiny interactive loop per target slot:

```python
def write_slot(idx):
    return readreg(2) + loadimm_u(0, idx) + indwrite(0, 2)
```

`READREG` blocks on `read(0, &reg2, 8)`, so for every slot I want to write, the VM program pauses and I send the next 8-byte value live over the socket after computing it from the leaks. This lets me build the whole ROP chain interactively, slot by slot, after I already know the leaked addresses.

## The hijack

Once the VM's own instruction stream runs out (or hits a byte outside `0x10`–`0x41`), execution falls through to `run_vm`'s epilogue — canary check, then:

```asm
add rsp, 0x158
pop rbx
pop rbp
pop r12
pop r13
ret            ; <-- pops what I wrote at idx 39
```

So writing a ROP chain starting at idx 39 onward gives me full control of execution the moment the VM "finishes."

### Gadgets

I scanned the shipped `libc.so.6`'s `.text` directly for byte patterns (verifying every candidate by reading raw bytes, not trusting `objdump`'s realignment of a mid-instruction jump target):

```
pop rdi; ret            libc + 0x2a3e5   (5f c3)
pop rsi; ret             libc + 0x2be51   (5e c3)
pop rdx; pop r12; ret    libc + 0x11f277  (5a 41 5c c3)
pop rax; ret             libc + 0x45e40   (58 c3)
syscall; ret             libc + 0x91206   (0f 05 c3)
xchg eax, edi; ret       libc + 0x164e3e  (97 c3)
```

That's enough to build a full raw-syscall ROP chain without touching any glibc wrapper functions — I can set `rax`/`rdi`/`rsi`/`rdx` and fire `syscall` directly, which matters because the sandbox allows the *syscall numbers* for `open`/`openat`/`read`/`write` unconditionally (recall: `arg_cnt=0`).

### The chain

```
openat(AT_FDCWD, "/flag.txt", 0)   -> rax = fd
xchg eax, edi; ret                  -> edi = fd   (see pitfall #2 below)
read(fd, buf, N)
write(1, buf, N)
```

## Two nasty pitfalls

### 1. The off-by-one-qword stack delta

To turn the leaked `argv` pointer (idx 37) into the frame base address I need for `addr_of(slot) = frame_base + 0x40 + slot*8`, I need a constant `RSP_DELTA` such that `frame_base = leak(idx37) - RSP_DELTA`. I derived this by hand, counting bytes through `_start` → `__libc_start_main` → `__libc_start_call_main` → `main` → `run_vm`'s prologues.

Locally (WSL), the exploit only worked with `RSP_DELTA = 0x2b0`. Against the **remote** target, the exact same exploit produced garbage or empty output. I isolated this with a minimal diagnostic — just `write(1, str_addr, len("/etc/passwd"))`, no `open()` at all — and swept the delta: `0x2b0` printed the *second half* of the string (`"swd\0..."`), proving my computed address was exactly one qword (8 bytes) too high; `0x2b8` printed the full, correct `"/etc/passwd"`. So the remote environment's stack layout sits 8 bytes off from my local WSL build (almost certainly due to a slightly different argv/envp footprint affecting the initial stack layout) — the exploit needs `RSP_DELTA = 0x2b8` specifically for the remote target.

### 2. The hardcoded file descriptor

After fixing the delta, a simple `open()` + `write(literal marker)` diagnostic worked perfectly against the remote. But the *real* chain — `open` → `read` → `write` — still returned completely empty output, with the connection staying open and silent rather than closing. That silence (no data, no EOF) was the tell: something was **blocking forever**, not crashing.

My chain assumed `open()`/`openat()` would return fd `3` (true locally, where only fds 0/1/2 are open before the call). On the remote server, something about its process/connection setup means the next free fd isn't 3. `read(3, buf, N)` was therefore reading from the wrong descriptor — one with no data ever coming — and hanging indefinitely.

The fix: don't assume the fd. Capture it dynamically. Right after `openat`'s `syscall; ret`, `rax` holds the actual returned fd. The `xchg eax, edi; ret` gadget moves it straight into `rdi`, which is exactly the register the next `read()` syscall needs for its first argument — so I just drop the `pop rdi, 3` step entirely and let the dynamic value flow through:

```
pop rax, SYS_openat
pop rdi, AT_FDCWD
pop rsi, &path
pop rdx/r12, 0, 0
syscall; ret                 ; rax = fd

xchg eax, edi; ret            ; rdi = fd   (dynamic!)

pop rax, SYS_read
pop rsi, &buf
pop rdx/r12, N, 0
syscall; ret

pop rax, SYS_write
pop rdi, 1
pop rsi, &buf
pop rdx/r12, N, 0
syscall; ret
```

I validated each step with scaled-down diagnostics before touching the real chain: first confirming the write-primitive placed the exact bytes I intended (always true, both locally and remotely, for every delta — this only proves the *write* worked, not that my *address math* was right), then an `open+write(marker)`-only probe (isolates whether execution survives `open()`), then adding `read()` back in with the dynamic-fd fix and the same literal-marker trick to confirm execution survives `read()` too. Once that printed cleanly on the remote host, I pointed the final chain at `/flag.txt` and got the flag on the first try.

## Final exploit flow

1. Connect, send a VM program that:
   - Leaks idx 37 (stack), idx 45 (libc) via `LOADIMM`+`INDREAD`+`PRINT`.
   - Interactively writes the ROP chain (string, buffer, 29-ish gadget/value slots) starting at idx 39, one `READREG`+`INDWRITE` pair per value.
2. Compute `frame_base`, `libc_base` from the leaks (`RSP_DELTA = 0x2b8` for remote).
3. Resolve every gadget/literal in the chain template against those bases and send the resulting 8-byte values over the wire.
4. Let the VM's instruction stream run dry → falls into the epilogue → `ret` pops the chain → `openat("/flag.txt")` → dynamic-fd `read()` → `write(1, ...)` sends the flag straight back down the same socket.

```
BYPASS_CTF{ink_vm_r4w_curs0r_oob_st4ck_r0p_f93cff54}
```

## Takeaways

- A sandbox that blocks `execve` but allows `open`/`read`/`write` unconditionally is not "no code execution," it's "no shell" — full ROP to raw syscalls is still a complete file-read primitive.
- An unbounded index used as `base + idx*8` where neighboring opcodes mask their indices is an obvious vuln once you line up all the opcodes side by side — the asymmetry between `MEMLOAD/MEMSTORE` (masked) and `INDREAD/INDWRITE` (unmasked) is the whole challenge.
- Stack-relative constants derived by static byte-counting can be right locally and wrong remotely (or vice versa) by exactly one qword if the two environments' `argv`/`envp` differ in size — always calibrate with a minimal, content-agnostic probe (a bare `write()` of a known string) before trusting a multi-step chain.
- When a chain "writes correctly" (verified via readback) but produces no output at all, suspect a *hang*, not a crash — and check every hardcoded fd/offset assumption that differs between your local test rig and the real target.
