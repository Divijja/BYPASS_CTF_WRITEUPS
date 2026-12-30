# The Last Exposure (100)

**Author:** 4N5H-007
**Flag:** `BYPASS_CTF{th3_c4m3r4_n3v3r_bl1nk3d}`

## Recon

The zip contained a single file, `footage.avi`: about 124 MB for 40 seconds of 480x270 video. `recon.py` walks the RIFF structure and shows why it is so large: 960 uncompressed 8-bit greyscale frames at 24 fps, with no audio track and no trailing data. With no compression, tiny pixel changes survive intact, so I suspected the data was hidden in the pixels.

The first 3 seconds are a title card with the rules:

![Title card](images/title_card.png)

The end card gives the other end of the chain, `61c61436`:

![End card](images/end_card.png)

## Finding the hidden data

Each CCTV frame has a CAP number in its footer. Frames with the same CAP-ID are the same exposure, so they should be identical. This matches the hint that "something between its memories changed".

I grouped the frames by the pixels of the CAP number, so I didn't need OCR. That gave 20 pairs. The clock only shows playback time, so I ignored the footer when comparing.

Within each pair, some pixels differed by exactly 4 grey levels, which is invisible by eye. Subtracting the frames and amplifying the result revealed a text record:

![Block 2 of the real message](images/diffs/diff_551_568.png)

All 20 images are in `images/diffs`.

## Removing the false records

There were 20 records but only 5 blocks in the real message. Every record had a valid hash on its own, so checking them one by one didn't expose the fakes. I had to follow the chain from the start tag `9f07be62` and see which path reached `61c61436`.

Each tag is the first 8 hex characters of `SHA256("PREV|NN|DATA")`.

| Block | Data | Tag |
|---|---|---|
| 01 | `BYPASS_CTF{` | `693a93d0` |
| 02 | `th3_c4m3r4_` | `84437af6` |
| 03 | `n3v3r_` | `8238ab5a` |
| 04 | `bl1nk3d` | `d52a77bc` |
| 05 | `}` | `61c61436` |

## Running it

```
pip install -r requirements.txt
python recon.py footage.avi
python solve.py footage.avi
```

I read the records off the diff images and typed them into `solve.py` by hand. Output:

```
20 pairs
decoy   BYPASS_CTF{th3_w4rd_w4s_n3v3r_3mpty} 28aba32f
decoy   BYPASS_CTF{th3_r3l4y_n3v3r_w3nt_d4rk} a769b943
VALID   BYPASS_CTF{th3_c4m3r4_n3v3r_bl1nk3d} 61c61436
```

Three paths form a complete flag, but only one ends on the expected tag.

## Flag

```
BYPASS_CTF{th3_c4m3r4_n3v3r_bl1nk3d}
```

## Takeaways

- A very large, uncompressed video suggests the data is in the pixels, since compression would destroy small changes.
- Two copies of the same image can be subtracted to reveal low-contrast hidden data.
- A valid hash on one block doesn't make it authentic. The whole chain has to link the known start to the known end.
