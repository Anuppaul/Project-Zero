# R12 · Native CPU optimization

[Paired measurements](../research/R12.md) · [Raw samples](run/samples.csv) · [R11 controls and features](../r11/README.md)

## Run

Linux x86-64 with GTK 3, glibc 2.34+ and SQLite 3. Run as a regular user. The executable contains the native instructions and UI. Both versions use the same local snapshot database and CSV export location. The R11 executable remains available.

```sh
cd r12
sha256sum -c SHA256SUMS
./resources
```

## Inspect the changes

| File | What changes on the one-second timer |
|---|---|
| [rows.z](rows.z) | A GLib hash table per GTK model retains persistent list iterators. Mark live rows, compare numeric fields, write changed values together, remove missing entries after enumeration. Keep the last disk and network text to avoid resetting identical buffers. |
| [process.z](process.z) and [groups.z](groups.z) | Feed both lists without clearing them. Process identity includes PID, state, owner and name. Group identity includes icon and name. A state or identity change replaces the row. |
| [metrics.z](metrics.z) | Compare display inputs before formatting CPU, memory, logical processor count, I/O, network and swap. Skip unchanged progress bar writes. History still advances. |
| [sensors.z](sensors.z) | Check each sysfs parent each sample. Skip the 16 failed reads when that directory is absent. Existing directories retain the indexed search and NVML remains supported. |
| [resources.z](resources.z) | Reuse the last UID lookup within a scan. Remove the duplicate initial sensor pass. Load CPU model and snapshot history at idle, with an initialization guard for immediate save/export. The first Apps scan still precedes window display. |

The application uses literal x86-64 bytes with symbolic references and the existing [native resolver](../r11/contract.txt). R11 supplies the unchanged GTK layout, CSS, graph, telemetry, GPU and storage fragments. Shell joins inputs. Python only observes separate processes and summarizes data. No C, Rust, assembler or language compiler builds the application.

The two additional writable state pages are N and S. Each starts with a hash table pointer. N+8 and N+24 cache the UID and its owned name. N+16 and S+16 own I/O text copies. N+32 holds the storage flag. N+64 stores four progress values plus one to distinguish zero from uninitialized. N+128 starts the pairs of metric inputs. Each 56-byte row record contains a 32-byte GtkTreeIter, four 32-bit numeric fields and a seen flag at offset 48. A sweep clears flags on survivors and frees absent rows.

## Reproduce

```sh
bash build.sh | cmp - resources
python3 summarize.py run | diff -u run/summary.csv -
bash compare.sh
```

The last command uses Python 3, xdotool, Xvfb and xauth on a fresh display. It writes a local series without screenshots. A new run takes several minutes. For UI tests, use disposable X11 sessions with ImageMagick installed. The desktop test replaces the evidence directory in the current checkout.

```sh
xvfb-run -a -s '-screen 0 1200x850x24' bash verify.sh
xvfb-run -a -s '-screen 0 1200x850x24' bash desktop.sh
```

[The fixture](fixture.z) uses the real GTK list stores and the same direct bytes as the executable. [The desktop scenario](desktop.sh) reuses the R11 test with a one-second wait for the search panel to close before navigating to Memory. See [test output](tests.txt).
