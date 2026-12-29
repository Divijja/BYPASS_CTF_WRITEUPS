import socket, struct, time, select

class Remote:
    def __init__(self, host, port, timeout=10):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(None)
        self.buf = b""

    def send_program(self, prog_bytes):
        self.sock.sendall(struct.pack('<I', len(prog_bytes)))
        self.sock.sendall(prog_bytes)

    def recv_exact(self, n, timeout=15):
        end = time.time() + timeout
        while len(self.buf) < n:
            r, _, _ = select.select([self.sock], [], [], max(0, end - time.time()))
            if not r:
                raise TimeoutError("timeout waiting for %d bytes, have %d" % (n, len(self.buf)))
            chunk = self.sock.recv(4096)
            if chunk == b"":
                raise EOFError("EOF waiting for %d bytes, have %d: %r" % (n, len(self.buf), self.buf))
            self.buf += chunk
        data = self.buf[:n]
        self.buf = self.buf[n:]
        return data

    def out_u64(self):
        return struct.unpack('<Q', self.recv_exact(8))[0]

    def send_u64(self, v):
        self.sock.sendall(struct.pack('<Q', v & 0xFFFFFFFFFFFFFFFF))

    def banner(self):
        return self.recv_exact(len(b"obelisk online.\n"))

    def drain(self, timeout=3):
        out = b""
        end = time.time() + timeout
        while True:
            r, _, _ = select.select([self.sock], [], [], max(0, end - time.time()))
            if not r:
                break
            try:
                chunk = self.sock.recv(4096)
            except Exception:
                break
            if chunk == b"":
                break
            out += chunk
        return self.buf + out

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass
