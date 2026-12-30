# R30-Q · English and Bengali input

[Linux x86-64 lab kit](dist/project-zero-expanded-r30q-lab-linux-x86_64.tar.gz) · [Usage](KIT.md) · [ABI](input.md) · [Checksums](SHA256SUMS) · [Evidence](../research/R30-Q.md)

![Native input window with English and Bengali text on private Xorg](preview.png)

The catalog adds [ID 288](../r30p/preedit.bin) to the previous 168 records. The native [ime-scalar](ime-scalar) consumer accepts GTK-style preedit character indices. [ime-window](ime-window) uses the same exact component in desktop callbacks. The previous 13 applications retain their original binary identities.

## Try the window

On an authorized Linux x86-64 desktop, check the archive before extraction. Run from the repository root in a fresh working directory for the extracted files.

```sh
kit=project-zero-expanded-r30q-lab-linux-x86_64
echo "7b64365391f6c32f51650d918b79ec00d54198d5b10abb55962d27202d8f4cbe  r30q/dist/$kit.tar.gz" | sha256sum -c - &&
dest=$(mktemp -d) &&
tar -xzf "r30q/dist/$kit.tar.gz" -C "$dest" &&
(cd "$dest/$kit" && sha256sum --quiet -c SHA256SUMS && ./examples/ime-window)
```

The window needs GTK 3, GDK, GLib, GObject, Pango, glibc and an installed Bengali font. It uses the system GTK input context and the active keyboard layout. Press Ctrl+A, Ctrl+C, Ctrl+X or Ctrl+V for selection and clipboard actions. Hold Shift with arrows, Home or End to extend the selection. Ctrl+Q quits. Content is in memory only. Copy text out before closing.

## Reproduce

Run `sh r30q/verify.sh` in a complete checkout on an authorized lab host. Use `STRICT_PIXELS=1 sh r30q/verify.sh` for strict screenshot identity with this lab. The GTK screenshot depends on host fonts and versions. The other six reference PNG comparisons are always strict.

Requirements include [R30-N prerequisites](../r30next/), GTK 3 with PyGObject for /usr/bin/python3, ICU 76, Xorg with dummy driver, XTEST, setxkbmap and the US and India Bangla XKB layouts. The verification uses separate temporary authenticated Xorg servers, local peers, IPC, shared memory, and disposable application directories. It never changes the active owner's keyboard layout. The process needs permission to use those lab resources.

The [external builder](build.py) appends the pinned R30-P bytes and reuses the R30-N literal stream recipe. The native SDK selector and Core produce and inspect the static consumer. [Window bytes](window.py), [surrounding-text logic](surrounding.py) and [dynamic ELF layout](gtk_elf.py) reproduce the separate desktop host. No compiler or assembler is used. Python runs only during packaging and verification. The archive contains no Python runtime or scripts.

The new [desktop test](test_desktop.py) runs the actual client with a second clipboard owner and XTEST. [Stream checks](test_consumer.py), [GTK comparisons](test_gtk.py), [surrounding requests](test_surrounding.py), [ELF checks](test_host.py) and [legacy links](test_legacy.py) cover complementary boundaries. See the [integrated run log](verification.log) for actual results. Expanded SDK acceptance remains 12/14.
