# Greyhaven: The Last Evacuation (150 pts)

**Author:** 4N5H-007
**Flag:** `BYPASS_CTF{RUN-19B7067568_ACK-59B72360AA_AK-6D62D1450D_CL-0B39B69950}`

> The quarantine zone of Greyhaven fell silent on September 17, 2034. In the final hours before its collapse, an evacuation register was transmitted through the last operational relay. Thirteen collections of digital evidence remain scattered across abandoned systems. Reconstruct the events, distinguish authentic records from misleading artifacts, and uncover what really survived the evacuation.
>
> Not everything that survived can be trusted.

This is a forensics chain: thirteen evidence folders, four questions, and every answer has to come from the same case. The data is full of decoys that match part of the way, so the method is to follow every candidate and reject it at the first rule it breaks.

## 1. First look

The zip holds a `README.md`, a `SHA256SUMS.txt` and 13 evidence folders: CSV, JSONL, EML, SQLite, PNG, PCAP, a FAT12 image and a nested zip. Each folder has a `collection_notes.txt` that says how to read it. These notes are the rules of the puzzle.

The four questions:

1. Which export run was durably committed by the verified operator?
2. Which relay acknowledgement confirms the accepted write of the finalized receipt?
3. What archive key is recovered from the committed document reconstruction?
4. Which closure identifier has both independent reviewers accepting the exact sealed register?

One oddity: `README.md` does not match its entry in `SHA256SUMS.txt`. Its rules agree with the collection notes, and the solution rests on the evidence files.

## 2. Picking the dispatch

`incident_report.md` gives the scope: an evacuation-register transfer from the **west gate**, seal ending **`7C2F`**, sent between **19:28:55 and 19:29:20 UTC**. Voided rows never count.

Three issued rows pass all of this:

| Dispatch | Issued (UTC) | Seal |
|---|---|---|
| `DS-9B021E7D45` | 19:29:03 | `QZ-58AB1-7C2F` |
| `DS-224E33C1DD` | 19:29:07 | `QZ-C835B-7C2F` |
| `DS-A6FFD1072B` | 19:29:10 | `QZ-F6761-7C2F` |

## 3. Operator and export run (answer 1)

- A session counts only if the reader says `GRANTED` **and** `VERIFIED`, with an active badge inside its validity window.
- Journal times are local. `UTC = local - offset_seconds`.
- The event must be `EXPORT_COMMIT` (not draft, begin or abort), between login and login + 120 s.

For `DS-224E33C1DD`: badge `BD-0E3521` was verified at 19:29:19 on `W-1642` (session `SS-F30D92BCCF`). `RUN-19B7067568` committed at 19:29:49. A second commit, `RUN-59A4561867`, is dated 19:28:07, before the login, so it is rejected.

The other two dispatches each have one valid run too (`RUN-7726212902`, `RUN-FA01307E75`), so they are followed further.

## 4. Receipt and acknowledgement (answer 2)

| Step | Source | Rule | Value |
|---|---|---|---|
| Review decision | Mail spool | `X-Relay-Status: ACCEPTED` | `MID-C987D7F5AE@relay.qz.invalid` |
| Download | Browser SQLite | `COMPLETE` and HTTP 200 | `DL-2830B5793CD705BD` |
| Scan | PNG tEXt fields | `FINAL`, same station and GUID | `CAP-F69D7BBA0C` on `SCAN-FD31` |
| Relay write | PCAP | only `ACK` counts | **`ACK-59B72360AA`** |

The capture shows `REQUEST`, `NACK` (`ACK-27E8293256`), `RETRY`, `ACK`. The NACK also carries an `ACK-` style ID, which is an easy wrong answer. Interrupted and cancelled downloads, and `PREVIEW` scans, are the other traps here.

## 5. Archive document and key (answer 3)

The FAT12 image has a recorder entry matching the ACK's volume, record tag and capture ID: `REC-498A4C4B2F`, journal ref `JR-9A589E77BF`.

In the archive journal only the `COMMITTED` transaction counts (`TX-144084BA9D`, bundle `BND-FD06446135`, revision 10). Staged and rolled-back rows share the same record.

The recovery set offers several candidate byte streams per fragment index. Take one per index, concatenate in order, and keep the combination whose SHA-256 equals the journal's `document_sha256`. The result is a JSON file containing **`AK-6D62D1450D`**.

## 6. Sealed register and closure (answer 4)

The blackout was at 20:00:00 UTC, and only the latest `VERIFIED` snapshot at or before it counts. That is `SNAP-BFA91C3A00` (19:31:27), member `M-CC6B1CD9.json`, manifest `MAN-4D43AA2C13`. Its bytes match the catalogue hash. An earlier verified snapshot, an unverified one and a post-blackout one are all decoys.

Closure needs `MEDICAL_REVIEW` and `GATE_REVIEW` both accepted, under one closure ID, on the exact hash:

| Closure | Medical | Gate |
|---|---|---|
| `CL-0B39B69950` | accepted | accepted |
| `CL-8C58F615E3` | accepted | **withdrawn** |

So the answer is **`CL-0B39B69950`**.

## 7. Why the other two dispatches fail

| Dispatch | Fails at |
|---|---|
| `DS-A6FFD1072B` | archive journal has only staged and rolled-back transactions |
| `DS-9B021E7D45` | reaches review, but neither closure ID has both acceptances |

## Running the script

```
pip install pillow
python3 solve.py Greyhaven_The_Last_Evacuation.zip
```

```
DS-9B021E7D45  issued 2034-09-17T19:29:03Z  ->  no closure accepted by both reviewers
DS-A6FFD1072B  issued 2034-09-17T19:29:10Z  ->  no committed archive document
DS-224E33C1DD  issued 2034-09-17T19:29:07Z  ->  COMPLETE

FLAG: BYPASS_CTF{RUN-19B7067568_ACK-59B72360AA_AK-6D62D1450D_CL-0B39B69950}
```

The script reads the PCAP and FAT12 image by searching for their JSON records directly. That is enough for this data, but it is not a general parser.

## Takeaways

- Read the collection notes first. Each one removes a class of decoys.
- Follow all candidates to the end. Two of them look right for several steps.
- Trust states and hashes, not names: `ACK` over `NACK`, `COMMITTED` over staged, and recompute every SHA-256.
