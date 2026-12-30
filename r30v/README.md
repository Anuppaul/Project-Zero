# R30-V native editing

The new `ime-native-edit` single surface replaces Pango-derived geometry/rendering in the new application with direct x86-64 callable IDs 295–300. The prior applications remain unchanged. See the [research report](../research/R30-V.md), [kit](KIT.md), [catalog audit](audit/AUDIT.md), and `dist/` archive.

Reproduce with `sh r30v/verify.sh` from a checkout with the same external lab dependencies as R30-S/U, including Python verification dependencies and authorized private Xorg. No compiler/assembler is used. The XWayland and IBus preflights in this directory are BLOCKED, not acceptance evidence.
