# The Breath We Lost (100 pts)

**Author:** 4N5H-007
**Flag:** `BYPASS_CTF{endure_and_survive}`

## The challenge

We get a zip with four chest radiographs (`Patient_01.png` to `Patient_04.png`), a checksum file, and a transmission made of three-letter words:

```
bat yak pin ape sun sun rut cup tin fin den elm net dew urn rag elm rut ash net dew rut sap urn rag vet ivy vet elm lid
```

The note says:

> The vocabulary is not on any single plate. Ignore what the eye can see. Even the smallest traces can cancel one another out.

## Reading the hint

I took the note one sentence at a time:

- **"not on any single plate"**: the data is split across the images.
- **"Ignore what the eye can see"**: the X-ray picture itself is a distraction.
- **"the smallest traces"**: least significant bits.
- **"cancel one another out"**: XOR.

So my plan was to XOR the LSB planes of the four images together.

## First checks

The PNG chunks held only standard data (`sRGB`, `gAMA`, `pHYs`, `IDAT`) with nothing appended after `IEND`. All four are 1024x1024 grayscale images saved as RGB, so one channel is enough.

## XORing the bit planes

Each LSB plane on its own is about 50% ones, which looks like pure noise. XORing any two of them still gives about 50%.

XORing all four drops to about 3.5% ones. That is far too sparse to be chance, so the noise had cancelled and something was left behind. Rendering the result as a black and white image gave this:

![Recovered lexicon](lexicon.png)

This is the missing vocabulary: each three-letter word stands for one character, and case matters.

## Decoding

Substituting each word in the transmission:

| Words | Text |
|---|---|
| `bat yak pin ape sun sun` | `BYPASS` |
| `rut cup tin fin den` | `_CTF{` |
| `elm net dew urn rag elm` | `endure` |
| `rut ash net dew rut` | `_and_` |
| `sap urn rag vet ivy vet elm` | `survive` |
| `lid` | `}` |

## Solve script

Run it with the folder of extracted images as the argument. It needs NumPy and Pillow.

```python
import sys
from pathlib import Path

import numpy as np
from PIL import Image

src = Path(sys.argv[1])

# XOR the least significant bit of all four radiographs
planes = [np.array(Image.open(src / f"Patient_0{i}.png"))[:, :, 0] & 1 for i in range(1, 5)]
hidden = planes[0] ^ planes[1] ^ planes[2] ^ planes[3]
Image.fromarray((hidden * 255).astype(np.uint8)).save("lexicon.png")

# Vocabulary as read from lexicon.png
words = ("ash bog cap dew elm fog gap hex ivy jar kit log mud net oak pod qat rag sap "
         "tar urn vet web axe yam zip ape bat cup fin pin sun tin yak rut den lid").split()
chars = "abcdefghijklmnopqrstuvwxyzABCFPSTY_{}"
lexicon = dict(zip(words, chars))

message = ("bat yak pin ape sun sun rut cup tin fin den elm net dew urn rag elm rut "
           "ash net dew rut sap urn rag vet ivy vet elm lid")
print("".join(lexicon[w] for w in message.split()))
```

## Flag

```
BYPASS_CTF{endure_and_survive}
```
