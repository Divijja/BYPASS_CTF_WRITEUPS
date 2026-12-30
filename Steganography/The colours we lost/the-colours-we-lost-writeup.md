# The Colours We Lost (150 pts)

**Author:** 4N5H-007
**Flag:** `BYPASS_CTF{18.607,73.875}`

## Challenge

We get a black-and-white photograph and a note:

> "Three words. Three colours. One destination. Remember the order: RGB."

## Initial analysis

The image looks grayscale, but the file is stored as RGB. In a true grayscale picture stored this way, R, G and B are usually equal for every pixel. Comparing the channels showed small differences (up to 7 levels), so the colour data was worth a closer look.

"Three colours" and "three words" suggested that each channel was hiding one word.

## Extracting the words

I took the least significant bit (LSB) of each channel and scaled it to black or white, so that any hidden pattern would be visible:

```python
from PIL import Image

img = Image.open("The_Colours_We_Lost.png").convert("RGB")

for name, channel in zip("RGB", img.split()):
    channel.point(lambda v: (v & 1) * 255).save(f"lsb_{name}.png")
```

Each output had a black box on the left side containing a word in white:

| Channel | Word |
|---|---|
| Red | IRONIC |
| Green | PARTIES |
| Blue | SOGGY |

## Finding the location

Three words that lead to a destination points to [what3words](https://what3words.com/), which assigns a three-word address to every 3 m square on Earth. In RGB order, the address is:

```
///ironic.parties.soggy
```

It resolves to a spot in Pune, India:

```
Latitude: 18.606929
Longitude: 73.875100
```

Rounded to three decimal places, that gives `18.607, 73.875`.

## Flag

```
BYPASS_CTF{18.607,73.875}
```
