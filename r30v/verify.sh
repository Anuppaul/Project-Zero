#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
for x in 295:layout 296:geometry 297:render; do
  id=${x%:*}; script=${x#*:}
  python3 -B "r30v/$script.py" "$work/$id.bin"
  cmp "$work/$id.bin" "r30v/$id.bin"
done
/usr/bin/python3 -B - "$work" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0,'r30v')
from bullet import shape,atlas,raster,records,ROOT
old={k:v[2] for k,v in records((ROOT/'r30u/expanded.pzc').read_bytes()).items()}
mask=atlas(old[291])
for k,b in {298:shape(old[290]),299:mask,300:raster(old[292],len(mask))}.items():
    (Path(sys.argv[1])/f'{k}.bin').write_bytes(b)
PY
for id in 298 299 300; do cmp "$work/$id.bin" "r30v/$id.bin"; done
python3 -B r30v/pack.py r30u/expanded.pzc "$work/295.bin" "$work/296.bin" "$work/297.bin" "$work/298.bin" "$work/299.bin" "$work/300.bin" "$work/expanded.pzc"
cmp "$work/expanded.pzc" r30v/expanded.pzc
python3 -B r30v/window.py "$work/expanded.pzc" "$work/ime-native-edit"
cmp "$work/ime-native-edit" r30v/ime-native-edit
python3 -B r30v/package.py "$work" "$work/dist"
name=project-zero-expanded-r30v-lab-linux-x86_64
cmp "$work/dist/$name.tar.gz" "r30v/dist/$name.tar.gz"
tar -xzf "$work/dist/$name.tar.gz" -C "$work"
tar -xzf r30u/dist/project-zero-expanded-r30u-lab-linux-x86_64.tar.gz -C "$work"
base="$work/project-zero-expanded-r30u-lab-linux-x86_64"; kit="$work/$name"
(cd "$base" && sha256sum -c SHA256SUMS >/dev/null)
(cd "$kit" && sha256sum -c SHA256SUMS >/dev/null)
for f in "$base"/bin/* "$base"/examples/*; do cmp "$f" "$kit/${f#"$base"/}"; done
echo 'PASS deterministic archive, all prior examples and tools preserved'
python3 -B r30v/test_host.py "$kit/examples/ime-native-edit"
/usr/bin/python3 -B r30v/test_wrap.py
/usr/bin/python3 -B r30v/test_geometry.py
/usr/bin/python3 -B r30v/test_viewport.py
/usr/bin/python3 -B r30v/test_bullet.py
/usr/bin/python3 -B r30v/test_window.py "$kit/examples/ime-native-edit"
/usr/bin/python3 -B r30q/test_desktop.py "$kit/examples/ime-native-edit"
/usr/bin/python3 -B r30r/test_xim.py "$kit/examples/ime-native-edit"
python3 -B r30v/catalog_replay.py "$kit"
