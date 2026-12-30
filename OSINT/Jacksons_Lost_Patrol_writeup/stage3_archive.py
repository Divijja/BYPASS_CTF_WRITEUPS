"""Stage 3: walk the 17-record encrypted archive, solving each record's puzzles.
Usage: python stage3_archive.py recovered.png dispatch.txt output_folder
Record key stream: SHAKE256("BT" || seq_u32be || previous answers), then zlib inflate."""
import sys, os, re, json, html, struct, hashlib, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solvers import SOLVERS

png, dispatch_file, out = sys.argv[1:4]
d = open(png, 'rb').read(); i = 8; recs = {}
while i < len(d):
    n = struct.unpack('>I', d[i:i+4])[0]
    if d[i+4:i+8] == b'aSTr':
        b = d[i+8:i+8+n]; recs[struct.unpack('>I', b[:4])[0]] = b[4:]
    i += 12 + n

prev = open(dispatch_file).read().strip()
os.makedirs(os.path.join(out, 'records'), exist_ok=True)
log = []
for seq in range(1, len(recs) + 1):
    c = recs[seq]
    ks = hashlib.shake_256(b'BT' + struct.pack('>I', seq) + prev.encode()).digest(len(c))
    doc = zlib.decompress(bytes(a ^ b for a, b in zip(c, ks))).decode()
    open(os.path.join(out, 'records', f'record{seq:02}.html'), 'w', encoding='utf8').write(doc)
    arts = re.findall(r'<article>(.*?)</article>', doc, re.S)
    if not arts:
        print('FINAL RECORD:', doc)
        open(os.path.join(out, 'flag.txt'), 'w').write(doc)
        break
    ans = []
    for art in arts:
        title = html.unescape(re.search(r'<h2>(.*?)</h2>', art, re.S)[1])
        text = html.unescape(re.search(r'<pre>(.*?)</pre>', art, re.S)[1])
        obs = {o['name']: o['json'] for s in re.findall(r'<script type="application/json">(.*?)</script>', art, re.S)
               for o in json.loads(s)}
        ans.append(SOLVERS[title](title, text, obs))
        print(f'solved record {seq}: {title}', flush=True)
        log.append(f'## Record {seq}: {title}\n{ans[-1]}\n')
        open(os.path.join(out, 'answers.txt'), 'w', encoding='utf8').write('\n'.join(log))
    prev = '\n'.join(ans)
