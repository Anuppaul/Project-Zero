# R9 · Native application runtime

**One core, four Linux programs.** The app supplies the instructions, external symbols, layout and event handlers. The 4 KiB core handles startup and dispatch. The 8 KiB packer includes a copy of that core. It writes an ELF you can move without installing Project Zero.

[Research record](../research/R9.md) · [Byte layout](ABI.md) · [AI authoring guide](AUTHORING.md) · [Test log](results.txt)

| Ink · count characters and lines | Thermo · convert °C to °F |
|---|---|
| ![Ink with two lines of text](ink.png) | ![Thermo at room temperature](thermo.png) |
| Type or paste text. Ctrl+K clears it. | Move the slider or press F1, F2 or F3. |

## Run the reviewed examples

Use Linux x86-64 with glibc 2.34+ and GTK 3 installed. Only the graphical apps need a display. Both CLI examples also load GTK because the runtime is shared. The packer itself uses Linux syscalls only.

**Treat every PZA or hex input as executable code.** Review its origin and bytes before running it. Use an isolated test machine without credentials for development. The checksums detect changes relative to this checkout. They cannot establish trust on their own.

From the repository root run

```sh
cd r9
sha256sum -c SHA256SUMS
./hello
printf 'one\ntwo\n' | ./count
./thermo
./ink
```

Close each window to continue. Count reports 8 bytes and 2 LF bytes. Ink counts GTK text characters and logical lines, including an empty final line.

## Make an executable from literal bytes

```sh
./zero-pack --contract
./zero-pack --hex < thermo.pza.hex > my-thermo && cmp my-thermo thermo && chmod +x my-thermo
./my-thermo
```

Raw mode uses `./zero-pack < thermo.pza > my-thermo`. Use a fresh destination. Shell redirection truncates an existing path even on failure. The packer leaves execution to the user. A model with file tools can use raw mode. Text-only clients can return hex. Both carry identical instructions. A general chat prompt alone is insufficient input to this program.

## Reproduce

```sh
bash verify.sh
xvfb-run -a bash verify.sh --gui
```

The optional verification harness uses Bash, GNU coreutils, grep and, for desktop checks, xdotool and an isolated X11 display with a US keyboard layout. The xvfb-run wrapper needs Xvfb and xauth. The recorded run used Xvfb directly. The harness opens test windows, sends input and stops them after checking titles. [SHA256SUMS](SHA256SUMS) covers the shipped executables, core, payloads and their literal hex. No scripts participate in the runtime or pack step.
