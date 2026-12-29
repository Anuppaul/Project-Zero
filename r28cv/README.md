# R28-CV — Accessible DBES desktop launcher

The DBES desktop launcher uses the accessible Inventory Tally for both
native `summary` and `profile` bundle workflows. Use the system Python and
desktop dependencies listed in [R28-CU](../r28cu/README.md).

```bash
umask 077
output_dir=$(mktemp -d "$PWD/dbes-desktop-XXXXXXXX")
python3 -I -B r28cv/dbes-launch.py summary --output-dir "$output_dir"
python3 -I -B r28cv/dbes-launch.py profile --output-dir "$output_dir"
```

Use the window with the keyboard, pointer or an AT-SPI client. Export each
required row, then close. A successful run prints the inspected JSON report
and publishes `summary.bundle` or `profile.bundle` under the private output
directory. Existing names are refused. The `inventory-tally` selector
provides direct CSV output through the same launcher.

The native publisher receives the display and cookie through the frozen
descriptor interface. Its additional fd 5 grants the private AT-SPI channel
only to the sealed producer, as fd 4 in that child. The consumer receives
the captured CSV through its existing pipe. Any failed export is latched
as in R28-AE, so a later Close cannot publish a successful bundle after an
export failure. The native inspector checks the exact accessible producer
identity and recomputes the receipt and CSV binding. Earlier pinned DBES
owner packets and the journal/recovery launcher retain their original
producer and receipt domain.

## Target verification

```bash
python3 -B r28cv/test_target.py
```

On Ubuntu 26.04 XWayland, both selectors passed with real AT-SPI actions,
three exact exported rows, matching native reports and producer pin checks,
and refusal to replace an existing bundle. The operator exercised keyboard
navigation, exports, Reset and Close using Orca 50.3 with the R28-CU launcher.
Independent accessibility review remains pending.

[Automated output](target-tests.txt) · [Orca operator observation](orca-observation.json)
