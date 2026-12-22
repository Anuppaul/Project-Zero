"""Offline R8 object tooling. The shipped GTK app and exporter require no Python."""
import argparse,hashlib,json,os,re,struct,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
CORE=ROOT/'board.core'
EXE=ROOT/'zero-export'
def sha(b):return hashlib.sha256(b).hexdigest()
def jsonbytes(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()
def require(v,why):
    if not v:raise ValueError(why)

# Explicit ABI offsets. Properties occupy fixed UTF-8 byte widths inside the UI.
SLOTS={'title':(12358,15),'heading':(12816,8),'prompt':(13712,26),'action':(13919,8),
       'search':(14173,13),'all':(14319,9),'special':(14380,13)}
COLOR=(22725,22762,22818,22841)
POLICY=bytes.fromhex('41548b455885c0742f83f8037416498b7c2420ff5360ffc03b45580f94c00fb6c0415cc3498b7c2418ff535083f8010f94c00fb6c0415cc3b801000000415cc3')
LOW=POLICY[:46]+b'\x02'+POLICY[47:]
EVENTS=['add','enter','save','dark','compact','quit','close','search','filter','focus','new']
HANDLERS=[0x1900,0x1900,0x1b00,0x1c00,0x1c40,0x1c80,0x1b40,0x1800,0x1800,0x1cc0,0x1d80]
def slots(doc):
    require(set(doc)==set(SLOTS)|{'namespace','accent','events','predicate','abi'},'fields')
    require(doc['abi']=='board/1' and doc['events']==EVENTS,'ABI or bindings')
    require(re.fullmatch('[a-z0-9]{5}',doc['namespace']),'namespace')
    require(re.fullmatch('#[0-9a-f]{6}',doc['accent']),'accent')
    require(doc['predicate'] in [POLICY.hex(),LOW.hex()],'unapproved native predicate')
    rows={0x1d00:bytes.fromhex(doc['predicate']),9299:doc['namespace'].encode()}
    for off in COLOR:rows[off]=doc['accent'].encode()
    for name,(off,width) in SLOTS.items():
        value=doc[name]
        require(isinstance(value,str) and value.strip() and value.isprintable() and not set(value)&set('<>&') and len(value.encode())<=width,name)
        rows[off]=value.encode().ljust(width)
    for i,offset in enumerate(HANDLERS):rows[0x2808+i*12]=struct.pack('<I',0x400000+offset)
    return sorted(rows.items())

def pack(rows):
    return b'PZ8A'+b''.join(struct.pack('<HH',off,len(b))+b for off,b in rows)
def apply(raw,rows):
    data=bytearray(raw)
    end=0
    for off,b in rows:
        require(end<=off and off+len(b)<=len(data) and b,'record range')
        end=off+len(b)
        data[off:end]=b
    return bytes(data)
def export(base,blob):
    result=subprocess.run([EXE],input=base+blob,capture_output=True,timeout=3,check=True)
    return result.stdout
def build(doc):
    base=CORE.read_bytes()
    require(sha(base)==CORE_HASH and sha(EXE.read_bytes())==EXPORT_HASH,'runtime mismatch')
    rows=slots(doc)
    blob=pack(rows)
    result=export(base,blob)
    require(result==apply(base,rows),'export mismatch')
    return blob,result
def restore(doc,candidate):
    canonical,result=build(doc)
    if candidate==canonical:return candidate,False
    # Only the explicit approved values may supply replacement bytes.
    return canonical,True
def delta(before,after):
    a=build(before)[1]
    b=build(after)[1]
    edits=[(i,v) for i,v in slots(after) if a[i:i+len(v)]!=v]
    return b'PZ8D'+bytes.fromhex(sha(a)+sha(b))+pack(edits)
def update(a,patch,approved):
    require(patch[:4]==b'PZ8D' and patch[4:36].hex()==sha(a),'wrong base')
    desired=build(approved)[1]
    require(patch[36:68].hex()==sha(desired),'wrong destination')
    result=export(a,patch[68:])
    require(result==desired,'unexpected bytes')
    return result
def read(name):return json.loads((ROOT/name).read_text())
def contract():
    return dict(abi='board/1',components=['board','editable row','search','filter','storage','theme'],
                limits={k:v[1] for k,v in SLOTS.items()},unit='UTF-8 bytes',template=read('todo.json'),
                low_priority_predicate=LOW.hex(),runtime=CORE_HASH,
                instructions='Use 5 lowercase ASCII letters or digits for a unique namespace. Keep all events. Use either exact predicate. No XML markup. Call zero_verify before saving.')
def persist(data,ext):
    root=Path.home()/'ProjectZero'/'r8'
    root.mkdir(parents=True,exist_ok=True,mode=0o700)
    path=root/(sha(data)+ext)
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as f:f.write(data)
    return str(path)
def serve():
    from mcp.server.fastmcp import FastMCP
    app=FastMCP('Project Zero R8',instructions='Use zero_create_app then zero_verify. Export only after approval. Never run generated apps.')
    @app.tool()
    def zero_create_app()->dict:
        """Get a reusable board object, fixed bindings and approved native policies."""
        return contract()
    @app.tool()
    def zero_set_property(doc:dict,name:str,value:str)->dict:
        """Return a validated board with one changed property."""
        changed=doc|{name:value}
        slots(changed)
        return changed
    @app.tool()
    def zero_verify(doc:dict)->dict:
        """Compare native and reference reconstruction without executing the application."""
        blob,image=build(doc)
        return dict(sha256=sha(image),object_bytes=len(blob),elf_bytes=len(image),executed=False)
    @app.tool()
    def zero_repair(doc:dict,object_hex:str)->dict:
        """Reconstruct damaged object data from an approved board description."""
        require(len(object_hex)<=16384,'object size')
        blob,changed=restore(doc,bytes.fromhex(object_hex))
        return dict(changed=changed,object_hex=blob.hex())
    @app.tool()
    def zero_delta(before:dict,after:dict)->dict:
        """Return a digest-bound incremental object update."""
        patch=delta(before,after)
        update(build(before)[1],patch,after)
        return dict(bytes=len(patch),patch_hex=patch.hex())
    @app.tool()
    def zero_export(doc:dict,sha256:str)->dict:
        """Save a non-executable ELF once under the user's ProjectZero/r8 directory."""
        image=build(doc)[1]
        require(sha(image)==sha256,'approval digest')
        return dict(path=persist(image,'.elf'),sha256=sha256)
    app.run(transport='stdio')
CORE_HASH='4f45a3ccfac69d0e008dffc0b2185c39293b0eb38cde5b710ba6fd5961c65449'
EXPORT_HASH='6d258823d53bb0fea3ecfb489081f9daae8190ec923457a4875776bb821ef4d9'

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['stdio','contract','build','object','repair','delta','update'])
    p.add_argument('doc',nargs='?',default='todo.json')
    p.add_argument('paths',nargs='*')
    a=p.parse_args()
    if a.action=='stdio':serve()
    elif a.action=='contract':print(json.dumps(contract(),indent=2))
    else:
        doc=read(a.doc)
        if a.action=='delta':out=delta(doc,read(a.paths[0]))
        elif a.action=='update':out=update(Path(a.paths[0]).read_bytes(),Path(a.paths[1]).read_bytes(),doc)
        elif a.action=='repair':out=restore(doc,Path(a.paths[0]).read_bytes())[0]
        else:out=build(doc)[int(a.action=='build')]
        sys.stdout.buffer.write(out)
