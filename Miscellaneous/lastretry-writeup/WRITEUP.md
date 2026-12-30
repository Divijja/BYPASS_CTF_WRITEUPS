# The Last Retry (BYPASS CTF, 200 pts)

- **Author:** jasuskixd
- **URL:** https://lastretry.isdf.tech
- **Flag:** `BYPASS_CTF{e2621e83763cad62ce2ae36f6c51}`

## Challenge

Clear 24 rounds of hand gestures in 88 seconds, using the webcam as the controller. One wrong gesture resets the run.

## Recon

The page loads three readable JavaScript modules (copies in `challenge-source/`):

| File | What it shows |
|---|---|
| `main.js` | Camera loop, and the `/api/run` calls (`start`, `answer`) |
| `gestures.js` | The full gesture recogniser and every gesture's finger rules |
| `tracking.js` | How long a gesture must be held before frames are submitted |

## Vulnerability

Hand tracking (MediaPipe) runs only in the browser. The server never receives video, only the landmark coordinates:

```json
{ "action": "answer", "token": "...", "samples": [ "6 frames of 21-point hands" ], "recoveryMs": 0 }
```

The server also sends the target gesture for each stage. It has no way to tell whether the coordinates came from a real hand, so this is a client-side trust flaw.

## Exploit

1. Build a synthetic 21-point hand for each finger pattern: extended, folded or pinching.
2. Check all 38 hand gestures locally with the game's own `recognizeDetailed()`.
3. Start a run. For each stage, wait 650 ms and send six slightly jittered frames for the requested target.

All 24 stages cleared in 17.7 s. No webcam or camera permission was used.

## Reproduce

1. Open https://lastretry.isdf.tech.
2. Open DevTools (F12) and go to the Console.
3. Paste the contents of `solve.js` and press Enter. If the console blocks pasting, type `allow pasting` first.

The flag is printed after stage 24.

## Possible fix

Coordinates sent by the client can always be forged. Server-side checks such as timing limits or anomaly detection on the landmarks only raise the effort. A reliable check would need the server to verify the video itself, and even that can be fed a fake camera.

## Tools

Claude Code (AI assistant) was used to read the source, write the solver and run it.
