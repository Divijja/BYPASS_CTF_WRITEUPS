# Butter+Flyyy (150)

**Category:** Steganography
**Challenge author:** Jack Sparrow
**Flag:** `BYPASS_CTF{YOu_GOt_FlaG}`

## Challenge

We get a zip with five PNG slices (`a.png`, `am.png`, `boy.png`, `good.png`, `i.png`) and this note:

> "The cities went quiet long ago, but the birds never left."

The rest of the description says one wire once carried five voices, each owning a single word, and ends with a hint that there is more on the wire than the eye can see.

| Clue | What it meant |
|---|---|
| Five voices, each owning a word | The five file names are words |
| The way a man vouches for himself | The sentence "I am a good boy" |
| The sky remembers where each one stood | The slices have fixed positions in one picture |
| More than the eye can see | Data hidden in the pixels |

## 1. First look

All five files are 8-bit RGB PNGs, 756 pixels high, with different widths. None had data after the `IEND` chunk or any text metadata.

## 2. Putting the birds back on the wire

Ordering the file names as `i`, `am`, `a`, `good`, `boy` and placing the slices side by side gives one continuous 1344×756 photo of sparrows on two wires.

![Joined image](joined.png)

## 3. Reading the hidden bits

I searched the low bit planes of the joined image, trying different channels, scan directions and bit orders. The flag appeared with these settings:

- Bit 0 (LSB)
- Row by row, R then G then B for each pixel
- 8 bits per byte, MSB first

```python
parts = [np.array(Image.open(f"{w}.png").convert("RGB"))
         for w in ["i", "am", "a", "good", "boy"]]
img = np.hstack(parts)
data = np.packbits(img.ravel() & 1).tobytes()
print(re.search(rb"BYPASS_CTF\{[^}]*\}", data).group().decode())
```

The same search on the individual slices did not find it. Reading row by row crosses all five slices, so the order has to be right.

The poses of the birds suggest a "birds on a wire" cipher, but decoding them was not needed to get the flag.

## Tools

Python 3, Pillow, NumPy

## Run it

```bash
python3 solve.py handout
```

## Flag

```
BYPASS_CTF{YOu_GOt_FlaG}
```
