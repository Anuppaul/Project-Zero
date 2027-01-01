# R44-B · Open a local HTML file in Zero Browser

[VM evidence](../research/R44-B.md) · [Signed v2 lab package](browser.pzapp) · [Resident and Files](access44.py) · [Ring 3 reader](reader44.py) · [Checksums](SHA256SUMS)

Zero Browser can now display a document selected in Zero OS Files. The selection gives the running browser read access to one file. The browser can still open its [signed local book](../os44a/README.md) without any disk grant.

[![Zero Browser displaying river.html with English and Bengali text on Zero OS](browser.png)](browser.png)

[Select in Files](files.png) · [Next page](page2.png) · [End of the journal](end.png) · [Permission withdrawn](revoked.png)

## In the guest

Use the R44-B resident and desktop together with browser version 2. This profile adds a Files command and a resident read operation to R43-U. Installing the app on an older image alone does not provide these operations.

1. Launch the installed Zero Browser. Press **F9** to switch to Files and **V** to mount the user volume. Check for the TPM verification message.
2. Use the arrows to select a nonempty, dense `.html` file. Press **O**. Files grants the selected browser instance read access and brings it to the front.
3. Use **Up / Down** to scroll by one row or **Page Up / Page Down** for five rows. **End** scans to the last screen. **Home** returns to the start. The green meter measures bytes received by the browser. The footer shows the first visible line.
4. Press **Backspace** or **X** to release the file and return to the book. **Esc** closes the app. To withdraw permission from Files, press **F9** then **X**. From the mounted list, use **V** to revoke. Switch back with **Tab** and **Enter**.

The caption shows a shortened filename. It cannot be used to enter a path. Disk links can display their text but cannot open another file. Select the next document explicitly in Files.

## Run a session

Use a full checkout on Linux x86-64 with the [Q35 Secure Boot lab](../os43h/README.md), [R36 font reference](../os36/README.md) and [R44-A prerequisites](../os44a/README.md). Run from the repository root with assertions enabled. Choose a fresh output directory for each command.

```sh
python3 -Bu os44b/open44.py --capture dawn
python3 -Bu os44b/open44.py --html os44a/pages/bangla.html --capture reading
```

The first command creates a boundary-test document and saves a real QEMU screen as `dawn/Zero-Browser-R44-B.png`. Replace the second command's input with a local HTML file in the [reader grammar](../os44a/README.md#document-profile). Use a simple ASCII filename of 6–63 bytes including the extension. The lab importer accepts at most 1 MiB. Append any sequence of `up down pgdn pgup end home` to save more frames. The runner provisions temporary PZFS media, installs the same signed package each time and sends keyboard input. Its disposable disks disappear when it exits.

## Reproduce the checks

```sh
set -eu
(cd os43u && sha256sum -c SHA256SUMS)
(cd os44a && sha256sum -c SHA256SUMS)
(cd os44b && sha256sum -c SHA256SUMS)
python3 -B os44a/check44.py
python3 -B os44b/issue44.py
python3 -B os44b/check44b.py
python3 -Bu os44b/verify44b.py --capture journal
python3 -Bu os44b/guards44.py --capture denials
python3 -Bu os44b/guards44.py --faults
python3 -Bu os44b/links44.py
python3 -Bu os44b/large44.py
python3 -Bu os44b/open44.py --capture boundaries
python3 -B -c "import sys,pathlib; sys.path.insert(0,'os44b'); import fixture44; pathlib.Path('journal/river.html').write_bytes(fixture44.river()[0])"
python3 -Bu os44b/open44.py --html journal/river.html --capture replay pgdn end home
cmp journal/browser.png replay/Zero-Browser-R44-B.png
cmp journal/page2.png replay/001-pgdn.png
cmp journal/end.png replay/002-end.png
cmp journal/browser.png replay/003-home.png
```

The offline checker inspects the linked resident, reconstructs and verifies the published package, and checks the archived screenshots against the logs. The VM commands exercise live guest behavior. The fault test alters only the two temporary lab disk images. Lab keys are unsuitable for production trust.

## Limits

The disk reader uses the R44-A subset of HTML, English and Bengali text, with a rolling 48-row buffer and five visible rows. The packaged book keeps its original limits. A malformed token can stop a later read even after earlier rows were visible. Network browsing, CSS, script execution and general Unicode support remain outside this release.

PZFS verifies the entire file before releasing each new 32 KiB window. This keeps memory bounded but repeated scans cost disk I/O. Seeking outside the retained rows can restart parsing from byte zero. See the [measurements and tradeoffs](../research/R44-B.md).
