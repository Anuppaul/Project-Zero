# R30-S · Native English and Bengali text

[Linux x86-64 lab archive](dist/project-zero-expanded-r30s-lab-linux-x86_64.tar.gz) · [Text ABI](text.md) · [Component audit](audit/AUDIT.md) · [Research and benchmark](../research/R30-S.md) · [Verification log](verification.log)

![Actual output from text-ink, converted from BMP to PNG](preview.png)

Two standalone programs read UTF-8 from standard input. [text-shape](text-shape) writes glyph IDs, advances, offsets and original UTF-8 byte ranges. [text-ink](text-ink) draws one line to a 960 × 96 BMP. Both use literal x86-64 machine code and embedded font assets. They need no display or installed fonts.

## Try the archive

From the repository root on Linux x86-64, verify and extract into a new directory.

```sh
kit=project-zero-expanded-r30s-lab-linux-x86_64
echo "c8f1a060186fd995126bccd5b689b61163162d82ff9061698eedb70a5525171e  r30s/dist/$kit.tar.gz" | sha256sum -c - &&
dest=$(mktemp -d) &&
tar -xzf "r30s/dist/$kit.tar.gz" -C "$dest" &&
(cd "$dest/$kit" && sha256sum --quiet -c SHA256SUMS &&
 printf 'Project Zero    কর্ম সূর্য বাড়ি দৌড় প্রিয় স্বাস্থ্য সফটওয়্যার অ্যাপ' | examples/text-ink > sample.bmp &&
 printf 'কিংবা English' | examples/text-shape > glyphs.bin &&
 pwd)
```

Use `printf` to avoid a terminal newline in a single-line image. Both commands allow 1,024 input bytes. The ink client rejects line breaks and overflowing text. The [existing desktop editor](KIT.md) and 14 other previous programs retain their R30-R bytes.

## Reproduce

Run `sh r30s/verify.sh` from a complete repository on the reference lab stack. [SHA256SUMS](SHA256SUMS) pins this directory. The runner rebuilds all three new records, both static programs and the archive, extracts and checks all 85 members, relinks 16 static applications and replays selection and inspection for every record. It runs the independent font, guard-page and clipboard tests, the five historical suites and the strict [R30-R regression](../r30r/verify.sh).

Use the [R30-R prerequisites](../r30r/) with Debian 13 x86-64, system Python 3.13, fontTools, Pillow, freetype-py, FreeType 2.13.3, HarfBuzz 10.2.0, Unicode 15.1 data in /usr/share/unicode, FFmpeg and the pinned repository fonts and Unicode corpus. The font layout step reads the original Noto tables, independent of HarfBuzz output. The [machine bytes](shape.py) and [client bodies](clients.py) use external byte layout and relative fixups. No compiler, assembler or Python runtime enters the new applications.

**12 of 14 bounded gates passed.** Real XWayland, wider native text editing and external IME services remain open. Read the [ledger](../research/SDK-EXPANSION.md) before treating a lab result as acceptance.
