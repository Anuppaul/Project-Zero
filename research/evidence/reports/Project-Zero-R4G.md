# Project Zero · R4-G | Six graphical applications, one shared runtime

**C required 108 payload tokens across the six sets of handlers. Native PZN1 required 172, or 59.26% more.** Both versions passed all 647 GUI checks per arm. The text utility was the only application where PZN1 needed fewer tokens and had lower median generation time. This reverses the R4-F aggregate result for this particular mix of tasks.

![Offscreen Qt captures](screenshots/Project-Zero-R4G-GUI.png)

## Measurements

| Application | C tokens | PZN1 IDs | C median ms | PZN1 median ms | PZN1 faster pairs | Checks passed per arm |
|---|---:|---:|---:|---:|---:|---:|
| PZ-002 calculator | 12 | 23 | 0.2230 | 0.3433 | 6/30 | 433/433 |
| Temperature | 19 | 37 | 0.2718 | 0.5919 | 4/30 | 40/40 |
| Split a bill | 16 | 40 | 0.2219 | 0.7401 | 2/30 | 37/37 |
| Color mixer | 11 | 29 | 0.1508 | 0.4877 | 7/30 | 43/43 |
| Text tools | 40 | 18 | 0.6244 | 0.2991 | 26/30 | 41/41 |
| Scoreboard | 10 | 25 | 0.1513 | 0.3327 | 2/30 | 53/53 |

| Metric | C | PZN1 |
|---|---:|---:|
| Tokens for one set of the six applications | 108 | 172 |
| Model steps including handler stops | 131 | 195 |
| Total emitted payload over 180 generations | 3,240 | 5,160 |
| Median per generation, pooled | 0.2476 ms | 0.4650 ms |
| Mean per generation | 0.4209 ms | 0.6738 ms |
| Median sum of six generation times by repetition | 2.3743 ms | 3.9207 ms |
| Median token decoding and module wrapping | 0.0262 ms | 0.0396 ms |
| Median module preparation, six samples | 141.3193 ms | 0.0509 ms |
| Module file sizes | 15,088–15,216 B | 1,072–1,122 B |

Generation covers the recurrent steps for the supplied list of handlers through their stop decisions. These are measured local model tokens, unrelated to ChatGPT billing. C preparation writes the wrapped source and invokes GCC with -O2, -fPIC, -shared and floating point contraction disabled. PZN1 preparation writes the rendered module. These separate costs exclude model loading and GUI startup. The modules use the same host. Neither file size includes Python, Qt or GUI code. No GUI throughput claim follows from these timings.

## Exactly what was generated

The same hand-written PyQt5 program loads either set of callbacks using the same function signatures. Both receive layout, input handling, numeric parsing, button dispatch, validation, formatting, state storage, return conventions and module scaffolding. PZ-002 is a Qt port of the calculator behavior. The shared host handles entry, pending operations, left-to-right chaining, zero division and error recovery. Its six generated callbacks implement addition, subtraction, multiplication, division, percent and negation. The 12 and 23 token figures cover only those expressions or machine instructions. They exclude the GUI and the calculator state machine.

The other generated functions implement temperature conversions, bill calculations, color transformation, ASCII character conversion and score updates. The C arm predicts expressions tokenized with o200k_base. The binary arm predicts native PZN1 Copy IDs for x86-64 instructions. The wrapper adds calling-convention setup and returns, and constructs a loadable ELF shared object without a compiler or linker. The binary labels include some long floating point constants. For example, the percentage handler loads the double 100 while C expresses the same operation as x/100. This is one source of the difference. A shared constant table was not used.

## Evidence and limits

The 256-dimensional recurrent model used a single readout with 105 active classes. Its training set comprised 23 known individual functions in each of two formats. The driver supplies the application composition and names of its functions. This measures reproducing learned functions together. It does not demonstrate synthesizing an unfamiliar interface, discovering new algorithms or generating a complete application from prose.

The benchmark ran from a directory without training labels, GUI files or prebuilt modules. The encoder was disabled. One warm-up per application and arm preceded 30 pairs per application. Order was balanced and pairs shuffled with seed 407. All 360 timed module images or C sources matched the artifacts used for the GUI checks. The verifier replays the model, checks step counts and verifies module hashes and the paired schedule. Timing is sensitive to scheduling, especially for short expressions.

Qt 5.15.15 ran on its offscreen platform with real widgets and QtTest events. The calculator checks include all 430 prior keypad sequences, keyboard input, a pending expression and its result. The other apps check ordinary inputs, boundaries and invalid inputs where applicable. Tests covered every button. One selected rendered state for each app matched pixel for pixel across arms. No physical desktop, window manager or human interaction was tested. Shared code can introduce shared errors, so expected values were checked independently of the screenshot comparison.

## Run on Ubuntu x86-64

Unpack the ZIP and open a terminal in the extracted folder. The bundled modules need Python 3 and PyQt5. On Ubuntu use the system Python with python3-pyqt5 installed. No model training or compiler is needed to open the supplied applications.

```sh
sha256sum -c SHA256SUMS --quiet
/usr/bin/python3 gui.py pz002 pzn1
/usr/bin/python3 gui.py pz002 c
```

Replace pz002 with temperature, split, palette, text or score to launch the other apps. For the widget checks alone use a new output folder.

```sh
/usr/bin/python3 gui_test.py local-screens
```

To reproduce all measurements, install GCC and the Python packages in requirements.txt for the benchmark interpreter. Make the o200k_base vocabulary available in tiktoken's cache for offline runs. GUI_PYTHON can point to a separate Python with PyQt5 and QtTest. Use a new destination for each replay.

```sh
GUI_PYTHON=/usr/bin/python3 sh replay.sh fresh-run
```

The ZIP includes the trained model, scripts, generated callbacks, both module sets, per-app results, builds.csv, trials.csv and screenshots/checks.csv. The latter contains the expected and observed GUI output for every functional check.

A second clean replay reproduced both token counts, all GUI checks and the six image matches. Its pooled median times were 0.2185 ms for C and 0.4086 ms for PZN1. The repeat directory contains those measurements separately. The tables use the first run only.
