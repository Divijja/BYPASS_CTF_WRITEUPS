import subprocess, struct, sys, time, os, select

class Local:
    def __init__(self):
        self.p = subprocess.Popen(
            ["/tmp/ob/ld-linux-x86-64.so.2", "--library-path", "/tmp/ob", "/tmp/ob/obelisk"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
        self.outfd = self.p.stdout.fileno()
        self.infd = self.p.stdin.fileno()

    def send_program(self, prog_bytes):
        os.write(self.infd, struct.pack('<I', len(prog_bytes)))
        os.write(self.infd, prog_bytes)

    def recv_exact(self, n, timeout=5):
        data = b""
        end = time.time() + timeout
        while len(data) < n:
            r, _, _ = select.select([self.outfd], [], [], max(0, end - time.time()))
            if not r:
                raise TimeoutError("timeout waiting for %d bytes, got %r" % (n, data))
            chunk = os.read(self.outfd, n - len(data))
            if chunk == b"":
                raise EOFError("EOF waiting for %d bytes, got %r" % (n, data))
            data += chunk
        return data

    def out_u64(self):
        return struct.unpack('<Q', self.recv_exact(8))[0]

    def send_u64(self, v):
        os.write(self.infd, struct.pack('<Q', v & 0xFFFFFFFFFFFFFFFF))

    def banner(self):
        return self.recv_exact(len(b"obelisk online.\n"))

    def drain(self, timeout=1):
        out = b""
        end = time.time() + timeout
        while True:
            r, _, _ = select.select([self.outfd], [], [], max(0, end - time.time()))
            if not r:
                break
            chunk = os.read(self.outfd, 4096)
            if chunk == b"":
                break
            out += chunk
        return out

    def close(self):
        try:
            self.p.stdin.close()
        except Exception:
            pass
        try:
            self.p.kill()
        except Exception:
            pass
        self.p.wait()

    def stderr_drain(self, timeout=0.3):
        fd = self.p.stderr.fileno()
        out = b""
        end = time.time() + timeout
        while True:
            r, _, _ = select.select([fd], [], [], max(0, end - time.time()))
            if not r:
                break
            chunk = os.read(fd, 4096)
            if chunk == b"":
                break
            out += chunk
        return out
