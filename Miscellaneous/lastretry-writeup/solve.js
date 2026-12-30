// The Last Retry (BYPASS CTF) solver.
// Usage: open https://lastretry.isdf.tech, open DevTools > Console, paste this whole file.
// No webcam needed: the server only ever receives hand landmark coordinates.

const G = await import('/gestures.js?v=8');

// ---------- 1. Build synthetic hands ----------
// 21 points per hand in MediaPipe order, wrist at the origin, wrist-to-middle-knuckle = 1.
const add = (a, b) => a.map((x, i) => x + b[i]);
const mul = (a, s) => a.map(x => x * s);
const MCP = [[-0.38, -0.95, 0], [0, -1, 0], [0.30, -0.95, 0], [0.55, -0.83, 0]]; // index..pinky knuckles

function hand(rule, jitter = 0) {
  const h = Array(21).fill(null);
  h[0] = [0, 0, 0];
  h[1] = [-0.35, -0.25, 0];
  const pattern = rule.pattern; // [thumb, index, middle, ring, pinky]: 1 up, 0 folded, null either
  const pinch = rule.pinch ? ['index', 'middle', 'ring', 'pinky'].indexOf(rule.pinch) : -1;

  MCP.forEach((m, i) => {
    const b = 5 + i * 4;
    h[b] = m;
    const u = mul(m, 1 / Math.hypot(...m)); // direction away from the wrist
    if (pattern[i + 1] === 1) {             // extended finger
      h[b + 1] = add(m, mul(u, 0.42));
      h[b + 2] = add(h[b + 1], mul(u, 0.28));
      h[b + 3] = add(h[b + 2], mul(u, 0.25));
    } else {                                // folded finger
      h[b + 1] = add(m, [0, -0.25, -0.25]);
      h[b + 2] = add(h[b + 1], [0, 0.2, -0.1]);
      h[b + 3] = add(h[b + 2], [0, 0.2, 0.05]);
    }
  });

  const tuckThumb = () => {
    h[2] = [-0.55, -0.5, 0];
    h[3] = [-0.4, -0.7, -0.15];
    h[4] = [-0.15, -0.75, -0.25];
  };

  if (rule.fist) {
    tuckThumb();
  } else if (pinch >= 0) {                  // bring thumb tip and one fingertip together
    const m = MCP[pinch], T = [m[0] - 0.18, m[1] - 0.22, -0.4], b = 5 + pinch * 4;
    h[b + 1] = add(m, [-0.02, -0.33, -0.12]);
    h[b + 2] = mul(add(h[b + 1], T), 0.5);
    h[b + 2][1] -= 0.08;
    h[b + 3] = add(T, [0.02, 0, 0]);
    h[2] = [-0.6, -0.5, -0.05];
    h[3] = add(mul(add(h[2], T), 0.5), [-0.1, 0, 0]);
    h[4] = add(T, [-0.02, 0, 0]);
  } else if (pattern[0] === 1) {            // thumb out
    h[2] = [-0.6, -0.5, 0];
    h[3] = [-0.85, -0.7, 0];
    h[4] = [-1.1, -0.9, 0];
  } else {
    tuckThumb();
  }

  return h.map((p, k) => p.map(v => Math.round((v + (k ? (Math.random() - 0.5) * jitter : 0)) * 1000) / 1000));
}

// Same object shape the real client produces for one camera frame.
function feat(id, jitter = 0.006) {
  const g = G.GESTURES[id], ids = g.pair || [id];
  const hands = ids.map(x => hand(G.ruleFor(x), jitter));
  return {
    pose: null,
    hands,
    world: hands,
    hints: hands.map(() => null),
    positions: ids.length === 2 ? [0.3, 0.7] : [0.5], // screen-left first for ordered pairs
    quality: ids.map(() => 1)
  };
}

// ---------- 2. Self-check against the game's own recogniser ----------
const ids = Object.keys(G.GESTURES).filter(G.isHandGesture);
const bad = ids.filter(id => Array.from({ length: 30 }).some(() => {
  const r = G.recognizeDetailed(feat(id), id);
  return !(r.label === id && r.confidence >= 0.65);
}));
console.log(`Self-check: ${ids.length - bad.length}/${ids.length} gestures recognised`, bad);

// ---------- 3. Play the run ----------
const api = async data => {
  const r = await fetch('/api/run', {
    ...(data ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) } : {}),
    cache: 'no-store'
  });
  const text = await r.text();
  try { return JSON.parse(text); }
  catch { return { ok: false, reason: `HTTP ${r.status} ${text.slice(0, 200)}` }; }
};
const sleep = ms => new Promise(r => setTimeout(r, ms));

let state = await api({ action: 'start' });
let retries = 0;
while (state.ok && !state.won) {
  await sleep(650); // roughly a normal gesture hold
  const samples = Array.from({ length: 6 }, () => feat(state.target));
  const res = await api({ action: 'answer', token: state.token, samples, recoveryMs: 0 });
  console.log(`Stage ${state.step}: ${state.target} -> ${res.ok ? 'ok' : res.reason}`);
  if (res.retry) {
    if (++retries > 8) break;
    continue;
  }
  state = res;
}

console.log(state.won ? `FLAG: ${state.flag} (${(state.elapsed / 1000).toFixed(1)}s)` : `Failed: ${state.reason}`);
