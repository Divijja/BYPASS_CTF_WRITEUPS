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
