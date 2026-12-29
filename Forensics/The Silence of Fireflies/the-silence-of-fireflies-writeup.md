# The Silence of Fireflies: CTF writeup

Dec 27, 2026 · @Ashwin

## The challenge

The flag is `BYPASS_CTF{YOU_CAN_TRUST_SPECTRO}`, drawn into the spectrogram of three audio files.

| Item | Detail |
|---|---|
| Challenge | The Silence of Fireflies, 150 points |
| Author | 4N5H-007 |
| Files | `The_Silence_of_Fireflies.zip` with three WAV files |
| Flag format | `BYPASS_CTF{...}` |

The story: a patrol recovered three fragments of a Firefly transmission. The operator who reported decoding it was found dead with his squad six hours later, which hints that the obvious answer is a trap.

## First look at the files

All three files are 16-bit mono PCM at 24 kHz, each 9.73 seconds long and exactly 467,084 bytes. Their headers held only the normal `fmt` and `data` chunks, with nothing appended.

The matching sizes suggested one recording cut into three. So I joined them in order (01, 02, 03) before analyzing them.

## Spectrogram: two hidden layers

The spectrogram showed a strip of tones near 700 Hz and two rows of large lettering higher up.

The tones are Morse code, with dots of about 80 ms and dashes of about 220 ms. They decode to:

```
BYPASS_CTF(D0NT_TRUST_Y0UR_34RS)
```

This looks like a flag, but I read it as bait. It says not to trust my ears, and Morse is the part you can hear. That pointed me to the lettering, which you can only see.

## Reading the lettering

The lettering uses a stylized font that looks faux-Asian. A is an underlined triangle, E looks like a backwards E, and F and R look almost the same.

| Row | What it reads |
|---|---|
| Top | `BYPASSCTFYOUCANT` |
| Bottom | `RUSTSPECTRO` |

The top row's last T starts the word that continues on the bottom row: CAN + TRUST. The lettering has no braces or underscores, so I added them to fit the flag format.

My first reading used leetspeak, `Y0U_CAN_TRUST_SP3CTR0`, copying the style of the Morse message. It was rejected. Reading the shapes as ordinary letters gave the accepted flag:

```
BYPASS_CTF{YOU_CAN_TRUST_SPECTRO}
```

## Solve script

This script joins the three files and saves the spectrogram as `spectrogram.png`. It needs NumPy and Pillow, and takes the folder of extracted WAV files as its argument.

```python
import sys, wave
import numpy as np
from PIL import Image

folder = sys.argv[1]
audio = np.concatenate([
    np.frombuffer(wave.open(f"{folder}/Transmission_0{i}.wav").readframes(10**7), dtype="<i2")
    for i in (1, 2, 3)
]).astype(float)

N, HOP = 1024, 160
window = np.hanning(N)
spec = np.array([np.abs(np.fft.rfft(audio[s:s + N] * window))
                 for s in range(0, len(audio) - N, HOP)]).T

db = 20 * np.log10(spec + 1)
low, high = np.percentile(db, 1), np.percentile(db, 99.7)
pixels = np.clip((db - low) / (high - low) * 255, 0, 255).astype(np.uint8)[::-1]
Image.fromarray(pixels).resize((1600, 600)).save("spectrogram.png")
```

## Takeaways

- Join split recordings before reading them, because words can run across the cuts.
- Treat the first flag-like string as suspect when the story warns of a trap.
- Don't carry leetspeak from one layer into another without evidence in the glyphs.
