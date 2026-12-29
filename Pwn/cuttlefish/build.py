import struct

def loadimm(reg, val):
    return bytes([0x10, reg]) + struct.pack("<q", val & 0xFFFFFFFFFFFFFFFF if val >= 0 else val, )

def loadimm_u(reg, uval):
    return bytes([0x10, reg]) + struct.pack("<Q", uval & 0xFFFFFFFFFFFFFFFF)

def mov(dst, src):
    return bytes([0x11, dst, src])

def add(a, b):
    return bytes([0x12, a, b])

def sub(a, b):
    return bytes([0x13, a, b])

def xorr(a, b):
    return bytes([0x14, a, b])

def memload(dst, idxreg):
    return bytes([0x20, dst, idxreg])

def memstore(idxreg, srcreg):
    return bytes([0x21, idxreg, srcreg])

def indread(dst, idxreg):
    return bytes([0x30, dst, idxreg])

def indwrite(idxreg, valreg):
    return bytes([0x31, idxreg, valreg])

def printreg(r):
    return bytes([0x40, r])

def readreg(r):
    return bytes([0x41, r])

def make_packet(program: bytes) -> bytes:
    assert 1 <= len(program) <= 0x800
    return struct.pack("<I", len(program)) + program
