# R30-N · Native media I/O

The Linux x86-64 lab covers file and pipe I/O for uncompressed images, audio and interleaved video. All four SDK entries and the consuming ELF use literal instruction bytes. FFmpeg, FFprobe and Python wave run only as external test oracles.

## SDK ABI v1

Each record takes `(destination pointer, u64 capacity, source pointer, u64 length, u32 mode, u32 configuration)` under SysV AMD64. Mode 0 encodes and mode 1 decodes. A nonnegative i64 result gives the exact bytes written. Invalid input returns -22 before writing. Callers supply mapped, stable, nonoverlapping buffers. Capacity cannot exceed 32 MiB. Empty input and noncanonical framing are rejected.

| ID | Configuration | Raw data | Encoded data |
|---|---|---|---|
| 267 | 0 | One to 4,194,304 little-endian BGRX pixels | Packed RGB24. Encoding drops X and decoding sets it to zero. |
| 268 | Width in low 16 bits, height in high 16 bits, each 1–2048 | Top-down BGRX surface | BMP with 54-byte header, negative height and 32-bit BI_RGB |
| 269 | Rate 8000–192000 Hz in low 24 bits and channel count 1 or 2 in high byte | Interleaved signed 16-bit little-endian PCM, whole frames, up to 16 MiB | Canonical 44-byte RIFF/WAVE PCM header and samples |
| 270 | 0 | 1–1024 units. Each contains a 64 × 48 top-down 32-bit DIB (12,288 bytes) followed by 320 mono s16le samples (640 bytes). Set the fourth pixel byte to 255 for opaque video. | Two-stream AVI with 25 frames/s and 8000 samples/s. Each video chunk precedes its synchronized audio chunk. |

The validators require the exact headers and chunk layout emitted by these entries. Other metadata, compressed codecs, indexes, device playback, capture and general-purpose container demuxing remain outside this profile.

## Consumer and verification

`media-io` accepts a 12-byte little-endian stdin prefix of record ID, mode and configuration as three u32 fields, followed by a payload of up to 1 MiB. It streams the result to stdout through the frozen SDK I/O entries in chunks up to 64 KiB. Exit status is zero for success and one for failure.

Run `python3 -B r30next/test_media.py <fixture-directory>` with FFmpeg and FFprobe available. The suite checked five RGB and BMP dimensions, eight PCM WAV configurations, all pixels and samples in one second of AVI, mutation of every byte of the three headers (422 cases), 100 frame chunk mutations, malformed lengths, aliasing, undersized buffers and maximum-size round trips for all four records. The PCM inputs contain silence and isolated test impulses.
