# Owner-reported observation (not independently authenticated)

The owner pasted terminal outputs from an apparent Ubuntu 26.04 x86-64
physical session, 4096-byte pages, DISPLAY :0, Wayland session, xauth
available; both native binaries' SHA-256 matched the expected pins.
Original collector returned BLOCKED: no unique authorized cookie. A
whitespace-tokenized diagnostic reported xauth exit 0, two records, one
unique valid cookie, configured XAUTHORITY. No cookie value was supplied.

With a temporary in-memory whitespace parser correction, owner reported
GUI opened, summary receipt file length 198, collector FAIL, and native
inspector decoded:
```json
{"rows":3,"first":[0,0,0],"last":[0,5,0],"min":[0,0,0],"max":[0,5,0]}
```
Expected frozen summary:
```json
{"rows":3,"first":[1,0,0],"last":[0,0,0],"min":[0,0,0],"max":[1,10001,1]}
```
Owner reported a second attempt FAIL without receipt details and requested
continued cloud work. No underlying receipt files or independent physical
witness review supplied. These observations support investigating parser
compatibility and report mismatch, not claiming full external physical
acceptance. Cloud recreated the first aggregate by a deliberately different
action sequence; that does not establish what the owner clicked, nor that
physical XWayland input mapping is correct or defective.
