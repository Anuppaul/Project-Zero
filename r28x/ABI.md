# Native Inventory Snapshot Summary ABI

No arguments; stdin only, stdout only for a successful compact JSON report. Record format exactly 6 ASCII digits, comma, 6 ASCII digits, comma, 6 ASCII digits, LF. Maximum 3,120 records (65,520 bytes); one-byte probe rejects any extra data. EOF required, including after final LF. Empty input is valid: all snapshot fields null. No whitespace, CRLF, header, quotes, missing delimiter, variable width, extra column, NUL, non-ASCII or truncated final record.

Fields in fixed order: rows, first, last, min, max. Each nonempty snapshot field is an array of three unsigned canonical decimal values in Received, Packed, Rejected order. Min/max independently per column; first/last preserve input order. Repeated snapshots are counted independently. No sum/delta, inferred reset, header, file mutation or durable receipt.

| Exit | Meaning |
| ---: | --- |
| 0 | Entire stdin valid, report written |
| 1 | Unexpected arguments |
| 2 | Extra input beyond 3,120 complete records |
| 3 | I/O or signal setup failure |
| 6 | Invalid record or truncated stream |

No report write before validated EOF. Output failures can expose partial JSON; exit 3 and caller must discard. Native SIGPIPE ignored. Existing read_some and write_all are blocking interfaces; caller owns timeouts, cancellation and complete producer/consumer status. SIGTERM delivered to the GUI may produce clean EOF at the consumer: consumer 0 is necessary, not sufficient, for workflow success.

The frame is 768 bytes: count +0, first +4, last +16, min +28, max +40, record +64, sigaction +96, JSON output +144. Caller literal instructions plus unchanged SDK components 100 and 101, catalog pin b16fd3b7f97382f1c3526149be993acad084291d0792987bc1e5f52513b9243c. No full input allocation, no interpreter or dynamic library. Native ELF entry and RX load via independent literal layout and installed native SDK.
