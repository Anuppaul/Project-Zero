# PZ-004 · Tasks

A Linux x86-64 task board in 24 KiB. The executable contains direct machine instructions, GtkBuilder layouts and styling. GTK 3 provides the widgets. [Research paper](../research/R8.md) · [Implementation map](ABI.md) · [Test results](gui-results.txt)

![Running direct-byte task board](dark.png)

## Try the application

Use a disposable Linux x86-64 desktop account with GTK 3, GLib 2.66+ and glibc 2.34+. Review the experimental files before use. From the repository root run

    cd r8
    sha256sum -c SHA256SUMS && ./todo

For an isolated trial use `XDG_DATA_HOME="$(mktemp -d)" ./todo`. This leaves the temporary directory for inspection. No compiler, model, Python server or decoder is required to run the exported app.

| Action | Control |
|---|---|
| Add | Type in the top box and press Enter or Add task. Ctrl+N focuses the box. |
| Edit | Change the row's title, optional date text or priority directly. |
| Complete or delete | Check the box or press Delete in the corresponding row. |
| Find | Ctrl+F, then enter a title substring. Choose All tasks, Open, Completed or High priority. |
| Appearance | Ctrl+D toggles dark preference. Ctrl+M toggles compact spacing. |
| Persist | Ctrl+S saves. Ctrl+Q and window close attempt to save before exiting. |

[Light theme](light.png) · [Compact layout](compact.png)

The 64 slots store up to 110 title characters and 10 date characters per row. Dates are plain text without scheduling or calendar validation. Blank titles free a slot. Delete has no confirmation or undo. Search uses libc strcasestr, so full Unicode case folding is unavailable. Inline edits refresh the filter on Save or when search/filter settings change. Appearance resets on restart. Only submitted tasks persist. A crash can lose edits since the last save.

Data lives at `$XDG_DATA_HOME/pz004/tasks.bin` or `~/.local/share/pz004/tasks.bin`. Use one instance per namespace. Concurrent writers can overwrite changes. No cloud sync or encryption. Startup exits with status 2 on a detected format error, failed initialization or inaccessible directory. Back up files before troubleshooting.

## Recreate an executable locally

Run these commands in r8 in a clean working directory. Only use reviewed objects. The low-level byte writer cannot establish whether machine code is safe.

    cat board.core todo.pz8 | ./zero-export > todo.export
    cmp todo todo.export
    cat board.core books.pz8 | ./zero-export > books.export
    chmod +x books.export
    ./books.export

The second board changes labels, accent color, storage namespace and native filter behavior. The screenshot shows only the low-priority book.

![Reading list with the low-priority filter](books.png)

## Attach to a local AI host

Create a Python environment only for the adapter and research tools.

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python verify.py --mcp
    .venv/bin/python lab.py contract

Example Codex stdio entry. Replace both paths with absolute paths on the host.

```toml
[mcp_servers.project_zero_r8]
command = "/absolute/Project-Zero/r8/.venv/bin/python"
args = ["/absolute/Project-Zero/r8/lab.py", "stdio"]
```

For clients accepting an mcpServers object, merge this entry into existing settings.

```json
{"mcpServers":{"project_zero_r8":{"command":"/absolute/Project-Zero/r8/.venv/bin/python","args":["/absolute/Project-Zero/r8/lab.py","stdio"]}}}
```

Example request for a tool-capable host

> Call zero_create_app. Use the returned board template to make a reading list. Change heading to Reading, namespace to books, special to Low priority and predicate to the supplied low priority policy. Verify it and show the digest. Wait for my permission to save. Never run the generated file.

| Tool | Behavior |
|---|---|
| zero_create_app | Returns the object template, component list and ABI limits |
| zero_set_property | Validates a property or selection of an approved native predicate |
| zero_verify | Compares two reconstructions and returns the SHA-256 |
| zero_repair | Restores a damaged object from an approved description |
| zero_delta | Generates a digest-bound change between reviewed objects |
| zero_export | Requires the exact digest and creates a non-executable file once in ~/ProjectZero/r8 |

The adapter invokes the local exporter. Only use a reviewed installation. The caller controls permission to invoke write tools. A digest checks identity and cannot substitute for consent. No rented server is needed for local stdio. Only the SDK was tested. Cloud and desktop hosts need separate acceptance tests.

## Repeat the research

- `python3 verify.py` checks core and object integrity, native/reference agreement, invalid inputs and deltas.
- `python3 reproduce.py | cmp - board.core` demonstrates exactly what the original application contributed.
- `python3 repair_demo.py` replays three damaged objects.
- `python3 lab.py update books.json todo books.delta | cmp - books.export` checks the second board.
- `bash replay.sh` builds only the C control and runs three task-board tests plus the reading board. Requires GTK 3 development files, GCC, pkg-config, Xvfb, xauth, xdotool, ImageMagick and a 1× English Adwaita desktop geometry. Use a disposable test environment.
- For measurements, prepare the local files below in a fresh copy. Run runtime.py only with reviewed binaries in an isolated display.

```sh
gcc -Os -s reference.c -o reference $(pkg-config --cflags --libs gtk+-3.0)
cat board.core todo.pz8 | ./zero-export > todo.export
cmp todo todo.export && chmod +x todo.export
.venv/bin/python measure.py
xvfb-run -a -s '-screen 0 1200x850x24' .venv/bin/python runtime.py
```

Measurement scripts overwrite local CSV files. The recorded runs used separate TCP Xvfb sessions because Unix display sockets were unavailable. Run the suite in a temporary checkout to preserve the recorded evidence.
