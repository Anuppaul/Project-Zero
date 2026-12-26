# R26-E — Reusable GUI primitives

![Actual authenticated Xorg Signal Panel with both toggles on](live.png)

A 3,318-byte standalone native Linux x86-64 X11 application uses three
cataloged machine-byte components (144 bytes total) and existing read/write
services. The unchanged native selector builds it and Core inspects it.
Read [ABI](ABI.md), [plan](PLAN.md) and [research report](../research/R26-E.md).

From the repository root:
```sh
sh r26e/verify.sh
```
Verification requires Linux x86-64, Python 3, Xorg dummy driver and fixed
font, X11/XTest libraries (external harness only), user/network namespaces
and private loopback TCP. Native runtime needs no shared application library.
The test uses a one-time randomized X11 cookie and never reads desktop secrets.

On a trusted local X11 display, only after checking the correct auth record:
```sh
xauth list :0 | awk '$2=="MIT-MAGIC-COOKIE-1"{print $3;exit}' | xxd -r -p |
  ./r26e/fixtures/signal-panel /tmp/.X11-unix/X0
```
The physical Unix socket path is not positively verified in the lab. The
authorized TCP inherited FD path is verified on a private Xorg server.
