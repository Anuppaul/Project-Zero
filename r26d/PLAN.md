# R26-D — Native SDK Unicode text primitive
Parent fe56e1653a26765f6e34d7530ec88c98999a7029 (R29-D); freeze the release authority work.
Add a reusable strict UTF-8 scalar counter for applications and future GUI text
widgets. Extend the exact R26-B catalog without changing any existing entries.
Use the frozen selector and inspector; native caller consumes bounded stdin and
writes an i64 result. Author all new instructions as literal machine bytes.
Accept all Unicode scalars including NUL, reject malformed sequences, overlong
encodings, surrogates and out-of-range values. Test against Python's independent
strict UTF-8 decoder, boundary cases and deterministic random inputs. No compiler,
assembler, performance comparison, hosted AI, physical or production claims.
