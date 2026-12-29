import subprocess, struct, time, os
p = subprocess.Popen(["/tmp/ob/ld-linux-x86-64.so.2", "--library-path", "/tmp/ob", "/tmp/ob/obelisk"],
                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
p.stdin.write(struct.pack("<I", 4))  # length=4, but don't send the 4 program bytes yet -> blocks on read
p.stdin.flush()
time.sleep(0.5)
print("PID", p.pid)
with open(f"/proc/{p.pid}/maps") as f:
    print(f.read())
p.kill()
