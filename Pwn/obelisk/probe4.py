import subprocess, struct, time, os

def run_once():
    env = dict(os.environ)
    p = subprocess.Popen(["/tmp/ob/obelisk"],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          cwd="/tmp/ob", env=env)
    p.stdin.write(struct.pack("<I", 4))
    p.stdin.flush()
    time.sleep(0.3)
    try:
        maps = open(f"/proc/{p.pid}/maps").read()
    except Exception as e:
        maps = "ERR " + str(e)
        err = p.stderr.read()
        print("stderr:", err)
    p.kill()
    p.wait()
    return maps

for i in range(3):
    print(run_once())
    print("----")
