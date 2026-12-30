# Native composition display projection

A position-independent x86-64 SysV function with no imports beyond two supplied
SDK callbacks. The Python layout file emits explicitly authored machine bytes
and calculates only label relocations; Python does not implement the runtime
projection.

```
RDI state pointer      RSI state bytes (2068)
RDX callback table    RCX callback table bytes (32)
R8  destination       R9  destination capacity in bytes
RAX signed required/written byte count or negative errno
```

The callback table contains four little-endian qwords: ID288 edit entry,
ID290 shape entry, ID290 shape descriptor pointer, ID290 descriptor size (32).
All callback code and referenced font/Unicode tables must be valid, readable,
stable throughout the call and nonaliased with writable buffers. The caller
provides readable extents, writable destination (unless querying), immutable
input state, and a stack with at least 280 KiB free in addition to callback
stack requirements. Concurrent mutation is not supported. Untrusted scalar
sizes, null pointers, integer wraparound and output overlap with state, callback
table or the direct shape descriptor are refused. Arbitrary inaccessible mapped
addresses are not discoverable by this function.

Input is the existing ID288 state ABI: five u32 values (committed length,
committed caret, committed anchor, preedit length, preedit caret) followed by
two 1024-byte UTF-8 regions. The operation validates a private state copy through
ID288; it does not modify the caller state. No-preedit is represented by zero
preedit length. Otherwise pending text is inserted at the committed caret,
without replacing selected committed bytes. Each of the prefix, pending and
suffix is shaped as a separate run, preventing contextual kerning/shaping
across a preedit styling boundary. When no preedit exists, the committed text
is shaped as one run.

Output consists of a 32-byte header of eight little-endian u32s:
display UTF-8 byte length, display caret, display anchor, preedit start,
preedit end (the latter two are UINT32_MAX when no preedit), glyph count,
reserved zero, reserved zero. All offsets are display UTF-8 byte positions.
A selection anchor before the insertion remains unchanged; an anchor after
the insertion is shifted by preedit length; an anchor equal to the committed
caret is mapped to the preedit caret. Each following 32-byte record contains:

- u32 glyph ID, i32 advance, i32 x offset, i32 y offset (ID290 units);
- u32 inclusive source start, u32 exclusive source end (display offsets);
- u32 flags: bit 0 means pending preedit, bit 1 means committed glyph overlaps
  the nonempty selection; all other bits zero;
- u32 reserved zero.

The maximum combined input is 2048 bytes; capacity is bounded at 196640 bytes
(header plus 6144 records). A null output with zero capacity is a size query.
A nonnull output must have positive capacity. Return -EINVAL for invalid
parameters, -ENOSPC when full output does not fit, or propagate a negative
callback result; no bytes of destination or caller state are altered on
refusal. Successful writes touch exactly the returned byte count.

Verification: compare native output to independent ID290 HarfBuzz-backed
reference records composed into the specified display view; exercise both
selection directions and collapse, empty state, invalid UTF-8/boundaries,
unsupported script, 2048-byte combined inputs, query/write agreement,
insufficient capacity, pointer/length refusals and guard-page/read-only input
checks. The benchmark includes ctypes dispatch, ID288 validation, ID290
shaping, staging and output copy; it excludes display-server transport and
rasterization. Run:

```
/usr/bin/python3 -B r30t/test_display.py
```

This is a reusable native glyph-view component, not a live XWayland, Wayland
text-input protocol or platform IME integration acceptance test.
