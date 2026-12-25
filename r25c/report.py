"""Optional external display of native report, no validation of ELF."""
import struct,sys,json
names={0:'OK',1:'arity',2:'input',3:'I/O',4:'header',5:'segment',6:'entry',7:'relocation evidence'}
b=sys.stdin.buffer.read(81)
if len(b)!=80 or b[:8]!=b'PZINSP01':raise SystemExit('invalid or incomplete inspector report')
status,profile,size,entry,count,index,*values=struct.unpack('<18I',b[8:])
if status:
 print(json.dumps(dict(status=status,category=names.get(status,'unknown'),index=None if index==0xffffffff else index),indent=2))
 raise SystemExit(status if status in names else 2)
else:
 print(json.dumps(dict(status=0,profile=profile,file_size=size,entry=hex(0x400000+entry),evidence_count=count,segments=[dict(offset=o,filesz=f,memsz=m,flags=k) for o,f,m,k in zip(*[iter(values)]*4) if m]),indent=2))
