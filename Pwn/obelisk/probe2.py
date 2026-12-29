import subprocess, struct, time, re

def run_once():
    p = subprocess.Popen(["/tmp/ob/ld-linux-x86-64.so.2", "--library-path", "/tmp/ob", "/tmp/ob/obelisk"],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    p.stdin.write(struct.pack("<I", 4))
    p.stdin.flush()
    time.sleep(0.3)
    maps = open(f"/proc/{p.pid}/maps").read()
    p.kill()
    p.wait()
    d = {}
    for line in maps.splitlines():
        addr = int(line.split("-")[0], 16)
        if "[heap]" in line and "heap" not in d:
            d["heap"] = addr
        elif "obelisk" in line and "ob" not in d:
            d["ob"] = addr
        elif "libc.so.6" in line and "libc" not in d:
            d["libc"] = addr
        elif "[stack]" in line:
            d["stack"] = addr
        elif "ld-linux" in line and "ld" not in d:
            d["ld"] = addr
    return d

for i in range(5):
    d = run_once()
    print(d, {k: hex(v - d["ob"]) for k, v in d.items()})
