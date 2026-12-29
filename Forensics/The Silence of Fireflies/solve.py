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
