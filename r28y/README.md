# R28-Y — sealed native application workflow supervisor

[Research](../research/R28-Y.md) · [ABI](ABI.md) · [Plan](PLAN.md) · [Dependencies](DEPENDENCIES.md) · [Native status cases](supervisor.txt) · [Fault cases](fault.txt)

The 19,661-byte static Linux x86-64 supervisor is directly literal-machine-byte authored. It embeds the exact unchanged Inventory Tally v7, Inventory Summary and CSV Profile v2 images, stages the selected pair in sealed CLOEXEC memfds, and executes only those fixed images. No standalone application paths, runtime interpreter or library are needed in the execution jail. User selects the summary or profile consumer, not an arbitrary executable.

```sh
# DISPLAY_FD is the number of an already connected, authorized blocking display stream.
# stdin is empty or exactly the existing 16-byte X11 cookie, then EOF.
# Bash pipefail retains the workflow's failure exit even if the external consumer succeeds.
set -o pipefail
./r28y/fixtures/workflow-supervisor.elf summary 60 3<&"$DISPLAY_FD" | cat > inventory-summary.json
```

The external cat/file consumer is not delivered runtime and owns file I/O/durability. Replace summary with profile for generic CSV statistics. The supervisor itself accepts only writable pipe/FIFO stdout. It withholds the private consumer report until both exact child wait statuses are zero. One 1–3600 second monotonic budget bounds native staging, supervision and report admission; cancellation/failure SIGKILLs only owned unreaped children and attempts reaping with a separate two-second cleanup budget. No arbitrary-executable support or inter-process receipt is promised.

Run `./r28y/verify.sh` in an authorized Linux x86-64 lab. `--new-only` skips full R28-X replay; `--require-production` returns 3 because production remains NOT_ACCEPTED. For retained lab evidence:

```sh
python3 -B r28y/test.py ./.r28y-owner-work ./.r28y-owner-evidence
```

Use fresh caller-owned directories, disposable private Xorg and a reviewed supervisor. Actual physical desktop, filesystem display path, hosted provider, production and other prior external gates remain open.
