"""Project Zero R6-A. Host-neutral, offline, non-executing byte transport."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys

LIMIT = 1048576
VERSION = 'PZ-BGF/1'
TARGET = 'linux-x86_64-elf'
RULES = """For Project Zero binary requests call pz_contract first. Design every
byte including headers, data and offsets yourself. Submit a complete manifest
to pz_validate. Only on an explicit request to save, use pz_save with the
validated digest. Never execute the artifact. Report validation separately
from functional testing. If you cannot produce valid bytes report the failure."""
SCHEMA = {
    'type':'object', 'additionalProperties':False,
    'properties':{
        'version':{'type':'string','enum':[VERSION]},
        'target':{'type':'string','enum':[TARGET]},
        'size':{'type':'integer','minimum':64,'maximum':LIMIT},
        'records':{'type':'array','minItems':1,'maxItems':8192,
                   'items':{'type':'string','maxLength':2*LIMIT+1,
                            'pattern':r'^(h([0-9a-f]{2})+|z[1-9][0-9]{0,6}|c[1-9][0-9]{0,6},[1-9][0-9]{0,6})$'}}},
    'required':['version','target','size','records']}

def contract():
    return dict(instructions=RULES, schema=SCHEMA,
                encoding='h + lowercase hex, zN zero bytes, cD,N copy N bytes from distance D with overlap. Decimal counts. No source, labels or macros.')

def expand(m):
    if (type(m) is not dict or set(m)!=set(SCHEMA['required']) or
        m['version']!=VERSION or m['target']!=TARGET):
        raise ValueError('invalid fields, version or target')
    size, records = m['size'], m['records']
    if type(size) is not int or not 64<=size<=LIMIT:
        raise ValueError('size out of range')
    if type(records) is not list or not 1<=len(records)<=8192:
        raise ValueError('invalid record list')
    out = bytearray()
    for i,r in enumerate(records):
        left = size-len(out)
        if type(r) is not str or len(r)>2*LIMIT+1:
            raise ValueError(f'invalid record {i}')
        if r.startswith('h') and len(r)%2 and len(r)//2<=left and re.fullmatch('h[0-9a-f]+',r):
            out.extend(bytes.fromhex(r[1:]))
        elif re.fullmatch('z[1-9][0-9]{0,6}',r) and int(r[1:])<=left:
            out.extend(bytes(int(r[1:])))
        elif re.fullmatch('c[1-9][0-9]{0,6},[1-9][0-9]{0,6}',r):
            distance,n = map(int,r[1:].split(','))
            if distance>len(out) or n>left:
                raise ValueError(f'copy out of range at {i}')
            for _ in range(n):
                out.append(out[-distance])
        else:
            raise ValueError(f'invalid or oversized record {i}')
    if len(out)!=size:
        raise ValueError('length mismatch')
    return bytes(out)

def inspect_image(data):
    ident,kind,arch,ver,entry,ph,_,_,hs,ps,count,*_ = struct.unpack_from('<16sHHIQQQIHHHHHH',data)
    if ident[:7]!=b'\x7fELF\x02\x01\x01' or (kind,arch,ver,hs,ps)!=(2,62,1,64,56):
        raise ValueError('expected ELF64 LE x86-64 ET_EXEC')
    if ph<64 or ph+ps*count>len(data) or not 1<=count<=128:
        raise ValueError('invalid program header table')
    mapped=False
    for i in range(count):
        typ,flags,offset,va,_,fs,ms,align=struct.unpack_from('<IIQQQQQQ',data,ph+i*ps)
        if typ==1:
            if fs>ms or offset+fs>len(data) or va+ms>2**64 or (align>1 and (align&(align-1) or (va-offset)%align)):
                raise ValueError('invalid load segment')
            mapped |= bool(flags&1 and va<=entry<va+fs)
    if not mapped:
        raise ValueError('entry outside file-backed executable segment')
    return dict(sha256=hashlib.sha256(data).hexdigest(),size=len(data),
                status='basic ELF checks passed',executed=False)

def validate(manifest):
    return inspect_image(expand(manifest))

def save(manifest,sha256,root):
    data=expand(manifest)
    result=inspect_image(data)
    if sha256!=result['sha256']:
        raise ValueError('digest mismatch')
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    path=root/(sha256+'.elf')
    with os.fdopen(os.open(path, os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),'wb') as f:
        f.write(data)
    return dict(result,path=str(path))

def config(host):
    exe=sys.executable
    args=[str(Path(__file__).resolve()),'stdio']
    if host=='codex':
        return '[mcp_servers.project_zero]\ncommand = '+json.dumps(exe,ensure_ascii=False)+'\nargs = '+json.dumps(args,ensure_ascii=False)
    key='servers' if host=='vscode' else 'mcpServers'
    return json.dumps({key:{'project_zero':{'command':exe,'args':args}}},indent=2)

def serve(root):
    from mcp.server.fastmcp import FastMCP
    from mcp.types import ToolAnnotations
    server=FastMCP('Project Zero',instructions=RULES,log_level='WARNING')
    read=ToolAnnotations(readOnlyHint=True,openWorldHint=False)
    @server.tool(annotations=read)
    def pz_contract() -> dict[str, object]:
        """Get the Project Zero native byte manifest schema and encoding rules."""
        return contract()
    @server.tool(annotations=read)
    def pz_validate(manifest:dict) -> dict[str, object]:
        """Check exact expansion and basic ELF layout without saving or executing."""
        return validate(manifest)
    @server.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False,openWorldHint=False))
    def pz_save(manifest:dict,sha256:str) -> dict[str, object]:
        """Create a non-executable file in the host output directory after user requests a save."""
        return save(manifest,sha256,root)
    server.run(transport='stdio')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['stdio','contract','validate','save','config'])
    p.add_argument('--host',choices=['codex','claude','vscode','generic'],default='generic')
    p.add_argument('--out',type=Path,default=Path.home()/'ProjectZero'/'artifacts')
    p.add_argument('--sha256')
    a=p.parse_args()
    if a.action=='stdio':return serve(a.out)
    if a.action=='config':return print(config(a.host))
    if a.action=='contract':return print(json.dumps(contract()))
    raw=sys.stdin.buffer.read(3*LIMIT+1)
    if len(raw)>3*LIMIT:raise ValueError('request too large')
    m=json.loads(raw.decode('utf8'))
    print(json.dumps(validate(m) if a.action=='validate' else save(m,a.sha256,a.out)))

if __name__=='__main__':
    try:main()
    except (ValueError,OSError,RecursionError) as e:
        print(json.dumps(dict(error=str(e))),file=sys.stderr)
        sys.exit(2)
