# PZ3 · Native text editor

PZ3 (PZ-003) is the third Project Zero application. Its 32,768-byte Linux x86-64 ELF contains the editor's machine instructions and GTK layout. It uses the host's GtkSourceView 4, GTK 3, GLib (2.66+) and glibc (2.34+). Library sizes are excluded.

![PZ3 editing a bilingual file in dark mode](preview.png)

## Run

From the repository root on an Ubuntu desktop with the dependencies installed, use

    cd pz3
    sha256sum -c SHA256SUMS
    ./pz3 field-notes.txt

Use ./pz3 for a blank session. If libgtksourceview-4.so.0 is missing, the Ubuntu package is libgtksourceview-4-0. Install fonts for the languages you need. Test on copies.

| Action | How it works |
|---|---|
| Three tabs | Click a tab to switch. New (Ctrl+N) resets the current tab after confirmation if needed. Each tab owns its text, history and path. |
| Open | Ctrl+O. Type or paste a local file path and press Enter. |
| Save | Ctrl+S. An unnamed document asks for a path. |
| Save As | Ctrl+Shift+S. The proposed name is selected. Enter a new path, confirm existing targets or press Escape to cancel. Successful saves bind the tab to the new path. |
| Edit | Ctrl+X, C, V or A with Ctrl held. Undo and Redo buttons use the active source buffer. Ctrl+Z and Ctrl+Y are bound. |
| Search | Ctrl+F focuses Find. Enter or F3 selects the next literal match with wraparound. Replace operates on a selected match. Replace all uses the active tab. |
| Appearance | Use the font picker, − and +, Dark and Lines. Zoom is bounded at 7–48 points for ordinary font sizes. The font button shows the chosen base font. |
| Status | Line and Unicode character counts, modified marker and draft status. Character count includes newlines. |
| Exit | Ctrl+Q or Close checks every tab. Yes discards all unsaved changes. No keeps the session. |

![Direct path prompt](save-as.png)

Paths are absolute or relative to the process working directory. There is no shell expansion or graphical folder browser. The prompt accepts paths with spaces without quotes.

## Recovery and limits

Every three seconds PZ3 checks for changed buffers and saves plaintext snapshots under $XDG_CACHE_HOME/pz3 (normally ~/.cache/pz3). Only one instance at a time holds the recovery lock. Check the lower-left status before relying on drafts. A successful save clears that tab's draft. Confirmed exit removes the session drafts. A forced exit leaves the latest completed snapshots. Restart with ./pz3 to recover them as modified untitled documents. Save each to a path you select. Recovery in tab 1 takes priority over a startup path.

Recent keystrokes can be lost. Cache cleanup can remove drafts. Keep separate backups. Avoid confidential text where plaintext caching is inappropriate. Use modest regular UTF-8 files. Reading and writing are synchronous. Saving can replace an inode. File conflicts, concurrent external modifications and aliases between tabs are not tracked. Preferences and clean tabs do not persist. A missing symbol or display may return status 2.

## Byte provenance

The ELF loader layout descends from PZ-002. PZ3 application instructions were entered as x86-64 bytes, with embedded declarative GtkBuilder XML. No assembler, application compiler, linker or source-language editor implementation was used. System libraries supply text editing primitives, undo history, search, rendering and file operations. The shell scripts drive the GUI for tests only.

    basenc --base16 -d pz3.hex > rebuilt
    cmp rebuilt pz3

| File offsets (hex) | Role |
|---|---|
| 0000–02ff | ELF headers, loader and relocation metadata |
| 0300–0fff | Startup, actions, UTF-8 I/O, direct path dialog and status |
| 1000–1fff | Strings and signal bindings, including reserved space |
| 2000–2fff | Dynamic symbol names |
| 3000–3fff | Tab state, editing, search, styling and close checks |
| 4000–4fff | Recovery lock, snapshots, file checks and exit |
| 5000–7fff | GTK layout and padding |

See [test results](TESTS.md) and [light mode](light.png).
