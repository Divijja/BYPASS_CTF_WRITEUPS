import sys, struct
from elftools.elf.elffile import ELFFile

f = open(sys.argv[1], 'rb')
elf = ELFFile(f)

def read(vaddr, n):
    for s in elf.iter_sections():
        a = s['sh_addr']
        if a and a <= vaddr < a + s['sh_size']:
            return s.data()[vaddr - a: vaddr - a + n]
    raise ValueError(hex(vaddr))

# which functions run before main
print('init_array:', [hex(x) for x in struct.unpack('<2Q', read(0x3d78, 16))])
for r in elf.get_section_by_name('.rela.dyn').iter_relocations():
    if r['r_offset'] in (0x3d78, 0x3d80):
        print('  reloc', hex(r['r_offset']), '->', hex(r['r_addend']))

rol = lambda v, n: ((v << (n % 8)) | (v >> (8 - n % 8))) & 0xff

# decoy check (verify_license)
print('decoy :', bytes(a ^ b for a, b in zip(read(0x20a0, 44), read(0x2060, 44))))

for name, x in (('normal (0x3c)', 0x3c), ('debugged (0xc3)', 0xc3)):
    dec = lambda va, n: bytes(b ^ x for b in read(va, n))
    S = dec(0x21e0, 256)
    K1, K2, R, T = (dec(va, 50) for va in (0x21a0, 0x2160, 0x2120, 0x20e0))
    perm = len(set(S)) == 256
    key = []
    for i in range(50):
        want = (rol(T[i] ^ K2[i], (8 - R[i] % 8) % 8) - K1[i]) & 0xff
        cands = [c for c in range(256) if S[c] == want]
        key.append(cands)
    flag = bytes(c[0] if c else 0x3f for c in key)
    ok = all((rol((K1[i] + S[flag[i]]) & 0xff, R[i]) ^ K2[i]) == T[i] for i in range(50))
    print(name, '| sbox is permutation:', perm, '| unique:', all(len(c) == 1 for c in key), '| forward check:', ok)
    print('  key  :', flag)
