# R10 · AI Native Application SDK

An AI author writes literal x86-64 instruction bytes and short references. A single 16 KiB Linux executable resolves the references, lays out R9 tables and emits an ELF to stdout. Each result contains the 4 KiB R9 core and can run independently of the SDK.

[AI contract](contract.txt) · [How it works](FORMAT.md) · [Research and measurements](../research/R10.md) · [Test log](results.txt)

![Tally session counter during a GTK test](tally.png)

## Try the local SDK

Use Linux x86-64 with glibc 2.34+ and GTK 3. CLI outputs also load GTK but need no display. The SDK itself uses Linux syscalls. Treat all inputs as executable code. Review the files first and use an isolated disposable environment for new apps. Checksums establish parity with this checkout only.

From the repository root

```sh
cd r10
sha256sum -c SHA256SUMS
./zero-sdk --contract
./zero-sdk < tally.z > my-tally && cmp my-tally tally && chmod +x my-tally
./my-tally
```

Use a fresh destination. Shell redirection can truncate an existing file. The SDK never starts its output. Tally supports F1 to subtract one, F2 to add one, F3 to add five and F4 to reset. State is in memory and stays between 0 and 999.

| Input | Behavior | What to inspect |
|---|---|---|
| [hello.z](hello.z) | Writes a greeting | Forward data address, exact R9 Hello identity |
| [count.z](count.z) | Counts bytes and LF on stdin | Forward and backward branches, state buffer, import |
| [tally.z](tally.z) | Interactive counter | GTK table, tagged callbacks, writable state, XML |

## Use with an existing AI

Give the assistant [contract.txt](contract.txt), the [R9 ABI](../r9/ABI.md), and a relevant example. With file access it can write the object locally. In text chat save its plain output as a .z file. No service or model is embedded. The file interface does not install a desktop plugin.

> Create a Project Zero R10 object for the requested task. Use the supplied contract. First describe effects and acceptance tests for review. Then return one complete .z artifact. Use references for addresses and calls. Preserve the AMD64 ABI. Do not execute the result. Report any unsupported requirement separately.

## Verify or measure separately

```sh
bash verify.sh
xvfb-run -a bash verify.sh --gui
python3 measure.py
```

Verification needs the sibling r9 directory, Bash and GNU coreutils. GUI verification also uses xdotool on an isolated X11 display. The recorded run used Xvfb directly. The optional measurement script uses tiktoken 0.14.0 with o200k_base and overwrites times.csv. The encoding must be cached for offline measurement. Python and Bash are external test tools only.
