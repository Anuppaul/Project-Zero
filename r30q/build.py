"""External byte packaging. Selection, relocation and inspection use the pinned native tools."""
from pathlib import Path
import hashlib
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CAT = '533a583a96b2ddd9c1ad4db712ab8097c08befaa50ce3d0955ed6332b384b02d'
CORE = '665f9e559db192c1518dd8aa666fa0ef0fae43b5f2cdb1c613bf9fe957462e1e'
SDK = '68b69a5dfb56963145efc4cae5f31c89f3f07eb4747402cbc3afd34d2b83fec1'
ADAPTER = 'b953073896223460ccb92dcb779a1db17dd77b059088003d715db905aac4d85a'
CLI = '26ec0c40c4501110441c011b853db90ae353a5ea30004df1a79a733cf4d8ed5b'
if not __debug__:
    raise SystemExit('Enable assertions')

def pinned(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f'Wrong SHA-256 for {path}')
    return data

def sha(data):
    return hashlib.sha256(data).digest()

def records(cat):
    magic, ver, count, total, reserved = struct.unpack_from('<8s4I', cat)
    off = 24 + count * 56
    assert (magic, ver, reserved, total) == (b'PZCAT01\0', 1, 0, len(cat)-off)
    entries = {}
    for i in range(count):
        k, v, n, a, mode, zero, digest = struct.unpack_from('<6I32s', cat, 24 + 56*i)
        b = cat[off:off+n]
        assert k not in entries and v == 1 and a > 0 and not a & (a-1)
        assert mode in (0,1) and zero == 0 and len(b) == n and n and sha(b) == digest
        entries[k] = (k, v, b, a, mode)
        off += n
    assert off == len(cat)
    return entries

def append(base, k, code):
    # The catalog stores a contiguous descriptor array followed by the payloads.
    count, total = struct.unpack_from('<II', base, 12)
    off = 24 + 56*count
    desc = struct.pack('<6I32s', k, 1, len(code), 16, 0, 0, sha(code))
    return (base[:12] + struct.pack('<II', count+1, total+len(code)) +
            base[20:off] + desc + base[off:] + code)

def request(cat, entries, component):
    # Reuse the original literal stream loop and its component relocations.
    sys.path[:0]=[str(ROOT/'r24a'),str(ROOT/'r30gk'),str(ROOT)]
    from r30next import textinput
    body, relocations, ids = textinput.code()
    assert ids == [100,101,287]
    parts = [(0,0,body,16,0), entries[100], entries[101], entries[component]]
    refs = b''.join(struct.pack('<6I', *row) for row in relocations)
    desc = b''.join(struct.pack('<6I32s',k,v,len(b),len(b),al,kind,sha(b))
                    for k,v,b,al,kind in parts)
    return (b'PZSDK01\0' + struct.pack('<8I',1,len(cat),len(parts),len(relocations),0,0,len(body),0)
            + cat + desc + refs + body)

def build(kit, out):
    sdk, core = kit/'bin/pz-sdk-expanded', kit/'bin/pz-core'
    pinned(sdk,SDK)
    pinned(core,CORE)
    base = pinned(kit/'catalogs/expanded.pzc', CAT)
    original = pinned(kit/'examples/ime-edit', CLI)
    old = records(base)
    assert len(old)==168 and max(old)==287
    adapter = pinned(ROOT/'r30p/preedit.bin', ADAPTER)
    assert adapter == bytes.fromhex((ROOT/'r30p/bridge.hex').read_text()) + old[287][2]
    cat = append(base, 288, adapter)
    entries = records(cat)
    assert list(entries.values())[:-1] == list(old.values()) and len(entries)==169
    assert entries[288] == (288,1,adapter,16,0)
    key = sha(cat).hex()
    def link(k):
        req = request(cat,entries,k)
        p = subprocess.run([sdk,key],input=req,capture_output=True,timeout=10,check=True)
        assert not p.stderr
        elf = p.stdout
        subprocess.run([core,'inspect'],input=elf,capture_output=True,timeout=5,check=True)
        return elf
    assert link(287)==original
    image = link(288)
    assert image[0x2e0:]==adapter and image[0x120:0x2e0]==original[0x120:0x2e0]
    req = request(cat,entries,288)
    damaged = bytearray(req)
    damaged[40+len(cat)+3*56+24] ^= 1
    for digest, packet in [(CAT,req),(key,req[:-1]),(key,damaged),(key,req[:100]+bytes([req[100]^1])+req[101:])]:
        p = subprocess.run([sdk,digest],input=packet,capture_output=True,timeout=10)
        assert p.returncode>0 and not p.stdout
    out.mkdir(parents=True,exist_ok=True)
    for name,data in [('expanded.pzc',cat),('ime-scalar',image)]:
        dest = out/name
        dest.write_bytes(data)
        dest.chmod(0o755 if name=='ime-scalar' else 0o644)
        print(name,len(data),sha(data).hex())
    print('PASS 168 preserved records, legacy ime-edit, native Core and 4 invalid requests')

if __name__=='__main__':
    build(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
