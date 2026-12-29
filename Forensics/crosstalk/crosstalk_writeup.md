# crosstalk (200 pts) writeup

**Author:** devjr
**Files:** `capture.pcap`, `dump.bin`
**Flag format:** `BYPASS_CTF{...}`

## Challenge

An endpoint was beaconing out while an encrypted blob sat on disk. The task is to work out what actually left the network, then open the blob with it. The updated description says the traffic carries a 16-byte key and `dump.bin` is a headerless XOR against a SHA-256 counter-mode keystream:

```
block_i = SHA-256(key + b"CTR" + i.to_bytes(4, "big"))
```

## 1. Looking at the capture

The capture is small: 16 DNS A queries from `10.0.0.5` to `10.0.0.53`, one per second. Every query asks for the same name:

```
6e6f745f7468655f7265616c5f6368616e6e656c.example.com
```

A long hex label looks like classic DNS exfiltration, so I decoded it first:

```
not_the_real_channel
```

So the name is a decoy.

## 2. Finding the real channel

If the name is identical in all 16 packets, the data has to be in a field that changes. I compared the headers:

| Field | Behaviour |
|---|---|
| Timestamp | regular, about 1 s apart |
| IP ID | counts up from `0x1000` |
| UDP source port | counts up from `40000` |
| DNS transaction ID | looks random |

The transaction IDs were the odd one out:

```
5532 5385 45e6 5f42 54a1 48af 45fb 5fbb
4c46 4fff 57a9 5f74 499c 44eb 53e3 214a
```

Each ID is two bytes. Reading only the high bytes (`55 53 45 5f ...`) as ASCII gives:

```
USE_THE_LOW_IDS!
```

That is a direct instruction. The low bytes, in packet order, give exactly 16 bytes:

```
3285e642a1affbbb46ffa9749cebe34a
```

This is the key.

## 3. Opening the blob

My first guess for a 16-byte key was AES, and none of the modes I tried gave anything readable. I also tried SHA-256 counter keystreams, but without the `CTR` label, so every byte came out wrong.

With the exact construction from the updated description, it was a matter of generating 16 blocks (512 bytes) of keystream and XORing them with `dump.bin`.

## Solve script

Standard library only. Run it from the folder that holds both files.

```python
import hashlib
import re
import struct

pcap = open("capture.pcap", "rb").read()
blob = open("dump.bin", "rb").read()

# Walk the pcap: 24-byte global header, then a 16-byte header per packet
off, txids = 24, []
while off < len(pcap):
    length = struct.unpack("<I", pcap[off + 8:off + 12])[0]
    packet = pcap[off + 16:off + 16 + length]
    off += 16 + length
    dns = 14 + (packet[14] & 0x0F) * 4 + 8   # Ethernet + IP + UDP
    txids.append(packet[dns:dns + 2])

print("high bytes:", bytes(t[0] for t in txids).decode())
key = bytes(t[1] for t in txids)
print("key:", key.hex())

stream = b"".join(
    hashlib.sha256(key + b"CTR" + i.to_bytes(4, "big")).digest()
    for i in range((len(blob) + 31) // 32)
)
plain = bytes(a ^ b for a, b in zip(blob, stream))

print(re.search(rb"BYPASS_CTF\{.*?\}", plain).group().decode())
```

The flag sits at byte offset 288 of the decrypted data, with random-looking filler around it.

## Flag

```
BYPASS_CTF{dns_txid_br34dcrumb_n0_s1gn4tur3_cr0ss_4rt1f4ct}
```

## Takeaways

- An obvious hex label in DNS can be bait. Check whether it actually changes between packets.
- Transaction IDs are supposed to be random, which makes them a quiet place to hide two bytes per query.
