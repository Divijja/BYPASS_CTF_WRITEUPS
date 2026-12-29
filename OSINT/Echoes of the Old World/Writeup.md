# Echoes of the Old World (250) - OSINT

**Author:** 4N5H-007
**Flag:** `BYPASS_CTF{John_&_Mary}`

## Challenge

We get a photo of a street pole with a QR code on it, a pixelated poster above
the QR, and a lit shop window in the background. A journal entry comes with it,
and the goal is to find "the name that replaced the one left behind".

## 1. First look

- The torn ads on the pole are in Polish ("ANTYKI", "MEBLE I INNE STARE RZECZY").
- The shop window reads "JUBILER", Polish for jeweller.
- The PNG had no useful metadata.

So the photo was taken in Poland, and the QR code was the best lead.

## 2. Decoding the QR code

OpenCV's detector found the code but returned an empty string, probably because
the paper curves around the pole. I cropped the code, upscaled it, and ran it
through `zxing-cpp` with several blur and threshold settings:

```python
import cv2, zxingcpp

img = cv2.imread("somewhere.png", 0)[335:475, 170:310]
found = set()
for s in (2, 3, 4, 6, 8):
    for g in (0, 1, 2, 4):
        b = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
        if g:
            b = cv2.GaussianBlur(b, (0, 0), g)
        otsu = cv2.threshold(b, 0, 255, cv2.THRESH_OTSU)[1]
        for c in (b, otsu):
            for r in zxingcpp.read_barcodes(c):
                found.add(r.text)
print(found)
```

Result:

```
http://845145127.com/316744223127.jpg
```

## 3. Recognising Cicada 3301

`845145127` is 503 x 509 x 3301, and 845145127.com is the domain from the 2012
Cicada 3301 puzzle. That puzzle published coordinates of real-world posters
carrying QR codes, and one of them was in Warsaw. The pixelated area in the
photo is most likely the cicada image, censored to hide the reference.

A Cicada 3301 wiki lists the Warsaw poster as:

- Coordinates: `52.216802, 21.018334`
- Address: ul. Oleandrów 6, Warsaw

## 4. Confirming the location

I opened Street View at those coordinates and went back to the July 2011
capture, about six months before the poster went up. Directly across the road,
at **Oleandrów 5**, was the shop from the photo, with the same "JUBILER"
lettering, teal frame and diamond-pattern grille.

## 5. Reading the riddle

The obvious answer is whatever replaced the jeweller. That unit is now Rojewscy
Biżuteria, but the journal says:

> We never shared a wall, though we shared a neighbour.

"The warmth of those windows" describes the jeweller's lit shopfront, seen by
someone else on the street. If the two shops shared a neighbour but not a wall,
there was exactly one shop between them, so the narrator's shop was two doors
from the jeweller.

In the 2011 capture, the units to the right of the building entrance were:

| Unit | 2011 |
|------|------|
| 1 | JUBILER (jeweller in the photo) |
| 2 | Hearing-test shop (the shared neighbour) |
| 3 | Blue-framed shop (the narrator's) |

## 6. Finding the new name

Google Maps and OpenStreetMap both list **JOHN & MARY**, a leather goods maker,
at Oleandrów 5. Its map position lines up with the third unit, so this is the
name that replaced the narrator's.

## Flag

```
BYPASS_CTF{JOHN_&_MARY}
```

## Takeaways

- If one QR decoder fails, upscale the image and try another.
- Historical Street View is ideal for "what used to be here" challenges.
- Read the flavour text closely. The shop in the photo was only the reference
  point, not the target.

## Tools

Python (OpenCV, zxing-cpp), Google Maps and Street View history, OpenStreetMap,
Cicada 3301 wiki
