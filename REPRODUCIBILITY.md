# Reproduce PZ-001

## Byte identity without execution

Use Python 3, GNU coreutils and a trusted checkout on Linux. Run from the repository root.

```sh
set -eu
sha256sum -c SHA256SUMS
work=$(mktemp -d)
python3 verification/decode.py machine-code/pz001.hex "$work/pz001"
cmp "$work/pz001" binary/pz001
cmp binary/pz001 pz001/calculator
cmp machine-code/pz001.hex pz001/calculator.hex
wc -c "$work/pz001"
```

Expected length is 2,560 bytes. The decoder only copies hexadecimal bytes and fills gaps with zeros. It refuses overlaps, output over 16 MiB and existing destination files. It does not assign addresses, translate instructions or execute the output.

## Functional checks

After inspection, use a disposable Ubuntu 24.04 x86-64 VM. See the [workflow](.github/workflows/pz001.yml) for dependencies. With GTK 3, Python AT-SPI, Xvfb and D-Bus installed, run as an ordinary user.

```sh
python3 tests/check.py
xvfb-run -a dbus-run-session -- env GTK_MODULES=gail:atk-bridge NO_AT_BRIDGE=0 /usr/bin/python3 tests/gui.py
```

Expect 127 terminal cases and a passing GTK smoke test. The original paths remain in the tests. The comparisons above establish that they refer to the same bytes as the research layout.

## Repeating the study

Byte reconstruction verifies an archived artifact. Independent model generation can yield different bytes. Follow the [method](METHODOLOGY.md) and retain trial records before comparing costs.

## R15 native performance profiling

Use the [R15 reproduction protocol](r15/README.md) in a disposable X11 session. It reconstructs both production ELFs and both direct-byte probe ELFs, validates their interaction behavior, and measures brief control and profiling windows separately. The [raw measurements](r15/run/) and [fixture pilot](r15/load/) are retained, with their assumptions and limitations in [the report](research/R15.md).

## R16 native UI invalidation

Use [the R16 reproduction protocol](r16/README.md) to rebuild literal bytes, run the exact native cache fixtures, compare the three production builds, and observe separate native call counters, cadence and process churn. Run all desktop interactions in a private data directory. See [research and limitations](research/R16.md).

## R17 workload scaling

Follow the [desktop reproduction steps](r17/README.md) for the native fixtures, isolated X11 interaction study, benchmark summaries and verification. Record the host type and distinguish Xvfb from a physical desktop.
