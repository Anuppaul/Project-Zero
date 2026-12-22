"""Record logical sizes for trusted local inputs and their loader dependencies."""
import csv
import hashlib
from pathlib import Path
import subprocess
import sys

out, ubuntu, r11, loader, *options = sys.argv[1:]
with (Path(out) / "sizes.csv").open("w", newline="") as stream:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["app", "kind", "file", "bytes", "sha256"])
    for app, main in [("ubuntu", Path(ubuntu)), ("r11", Path(r11))]:
        def record(kind, path):
            writer.writerow([app, kind, path.name, path.stat().st_size,
                             hashlib.sha256(path.read_bytes()).hexdigest()])
        record("main", main)
        if app == "ubuntu":
            for helper in sorted((main.parents[1]/"libexec/resources").glob("resources-*")):
                record("helper", helper)
        listing = subprocess.check_output([loader, *options, "--list", main], text=True)
        libs = {Path(loader).resolve()}
        for entry in listing.splitlines():
            if " => " in entry:
                name, path = entry.strip().split(" => ")
                if name.startswith("ld-linux"):
                    continue
                libs.add(Path(path.split(" (0x")[0]).resolve(strict=True))
        for lib in sorted(libs, key=lambda x: x.name):
            record("shared", lib)
