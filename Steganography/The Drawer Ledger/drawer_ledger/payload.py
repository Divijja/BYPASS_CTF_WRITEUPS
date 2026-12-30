"""Xd.npy -> un-shuffle the inner 192x192 square by its index rails and pack the bytes."""
import numpy as np

X = np.load('Xd.npy')
inner = X[16:, 16:]

def index(q):  # four base-4 digits, MSB first
    return q[0] * 64 + q[1] * 16 + q[2] * 4 + q[3]

col = index(X[8:12, 16:])      # rows 8-11 of each data column
row = index(X[16:, 8:12].T)    # columns 8-11 of each data row
assert sorted(col) == list(range(192)) and sorted(row) == list(range(192))
out = np.zeros_like(inner)
out[np.ix_(row, col)] = inner
q = out.ravel().reshape(-1, 4)
data = bytes((q[:, 0] * 64 + q[:, 1] * 16 + q[:, 2] * 4 + q[:, 3]).astype(np.uint8))
print(data[:4], int.from_bytes(data[4:6], 'big'))
assert data[:4] == b'DRWR'
open('payload_place_row.bin', 'wb').write(data)
