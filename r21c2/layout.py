"""Pack the existing literal byte fragments into a static ELF; no compiler/assembler.
Grammar: :label, /label (literal E8 + rel32), %label (rel32),
hex bytes and quoted ASCII. No imports or absolute pointers.
"""
import re,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
APPS=('commit','get','check','recover','snapshot')
TOKEN=re.compile(r'"[^"\n]*"|[:/%](?:\.[A-Za-z]{2}|[A-Za-z])|[0-9a-fA-F]+|\s+')
def pack(src):
    # _start: argc/argv from initial stack, call entry, exit with EAX status.
    code=bytearray.fromhex('488B3C24 488D742408 E8 00000000 89C7 B83C000000 0F05 0F0B')
    labels={};fix=[(10,'E')]
    pos=0
    while pos<len(src):
        m=TOKEN.match(src,pos)
        if m is None:raise ValueError(f'unknown byte notation at {pos}')
        t=m.group();pos=m.end()
        if t.isspace():continue
        if t[0]==':':
            if t[1:] in labels:raise ValueError('duplicate label '+t)
            labels[t[1:]]=len(code)
        elif t[0] in '/%':
            if t[0]=='/':code.append(0xe8)
            fix.append((len(code),t[1:]));code.extend(b'\0'*4)
        elif t[0]=='"':code.extend(t[1:-1].encode('ascii'))
        else:code.extend(bytes.fromhex(t))
    for offset,name in fix:struct.pack_into('<i',code,offset,labels[name]-offset-4)
    entry=0x400000+176;size=176+len(code)
    elf=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,entry,64,0,0,64,56,2,0,0,0)
    ph=struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)
    stack=struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)
    return elf+ph+stack+code
def source(app,txn=None):
    if app not in APPS:raise ValueError(app)
    base=ROOT.parent
    return (base/'r21/lib/io.z').read_text()+(base/'r21b/lib/store.z').read_text().split(':.dC ')[0]+(txn if txn is not None else (ROOT/'lib/txn.z').read_text())+(base/'r21c/app'/f'{app}.z').read_text()
def build(app,txn=None):return pack(source(app,txn))
if __name__=='__main__':
    for app in APPS:
        out=ROOT/app;out.write_bytes(build(app));out.chmod(0o755)
