"""Literal x86-64 EFI entry; Python performs byte placement and PE layout only."""
import argparse
from pathlib import Path
import struct
BASE=0x400000
CAP=65536
TEXT=0x1000
REPORT_FMT='<8sII6QII3Q'
assert struct.calcsize(REPORT_FMT)==96
def align(n,a):return (n+a-1)&-a
def u32(x):return struct.pack('<I',x)
def u64(x):return struct.pack('<Q',x)
class Bytes:
    def __init__(self):self.raw=bytearray();self.labels={};self.fix=[]
    def h(self,s):self.raw.extend(bytes.fromhex(s))
    def q(self,n):self.raw.extend(u64(n))
    def l(self,name):assert name not in self.labels;self.labels[name]=TEXT+len(self.raw)
    def r(self,op,label):self.h(op);self.fix.append((len(self.raw),label));self.h('00000000')
    def finish(self):
        for off,label in self.fix:struct.pack_into('<i',self.raw,off,self.labels[label]-(TEXT+off+4))
        return bytes(self.raw)
def entry(payload):
    a=Bytes();h,l,r,q=a.h,a.l,a.r,a.q
    def j(c,label):r('0f'+c,label)
    l('entry')
    # MS x64 EFI entry, preserve nonvolatile GPRs, aligned shadow area + fifth arg.
    h('53 4154 4155 4156 4157 4883ec30 4989cc 4989d5')
    r('4c8d3d','report');r('4c3b3d','anchor');j('85','bad_anchor')
    h('31c0')
    for off in range(0,96,8):h('498947'+f'{off:02x}')
    h('48b8');a.raw.extend(b'PZBOOT01');h('498907 41c7470801000000 41c7470c60000000')
    h('4d896718 4d896f10')
    r('488d05','map');h('49894720')
    h('4d85e4');j('84','invalid')
    h('4d85ed');j('84','invalid');h('41f6c507');j('85','invalid')
    h('48b8');q(0x5453595320494249);h('49394500');j('85','invalid')
    h('41837d0c78');j('82','invalid');h('41837d1400');j('85','invalid')
    h('4d8b7560 4d85f6');j('84','invalid');h('41f6c607');j('85','invalid')
    h('48b8');q(0x56524553544f4f42);h('493906');j('85','invalid')
    h('41837e0c40');j('82','invalid');h('41837e1400');j('85','invalid')
    h('49837e3800');j('84','invalid') # GetMemoryMap
    h('4d897750 49c7475801000000')
    # Optional console message before snapshot. It is not a terminal acceptance receipt.
    h('498b4d40 4885c9');j('84','memory');h('f6c107');j('85','memory')
    h('488b4108 4885c0');j('84','memory');r('488d15','message')
    h('ffd0 4885c0');j('85','memory');h('49834f5802')
    l('memory')
    h('49c7472800000100 498d4f28');r('488d15','map');h('4d8d4730 4d8d4f38 498d4740 4889442420 41ff5638')
    h('4885c0');j('85','status')
    # EFI_MEMORY_DESCRIPTOR_VERSION 1, exact multiple stride, bounded bytes.
    h('498b4728 4885c0');j('84','compromised')
    h('483d00000100');j('87','compromised');h('498b4f38 4883f928');j('82','compromised')
    h('4881f900100000');j('87','compromised');h('f6c107');j('85','compromised')
    h('41837f4001');j('85','compromised')
    h('31d2 48f7f1 4885d2');j('85','compromised');h('41894744 4189c3 498b5f20')
    # Each descriptor must have aligned physical/virtual starts, nonzero page count,
    # and a representable exclusive physical end. Unknown/vendor types are retained.
    l('descriptor')
    h('488b4308 66a9ff0f');j('85','compromised')
    h('488b5318 4885d2');j('84','compromised')
    h('4989d2 49c1ea34');j('85','compromised')
    h('48c1e20c 4801d0');j('82','compromised')
    h('488b4310 66a9ff0f');j('85','compromised')
    h('4801cb 41ffcb');j('85','descriptor')
    h('49834f5804 498b5720 4d8b4728 4d8b4f38 4c89f9')
    r('e8','payload');r('e9','status')
    l('invalid');h('48b8');q(0x8000000000000002);r('e9','status')
    l('compromised');h('48b8');q(0x8000000000000021)
    l('status');h('49894748')
    l('done');h('4883c430 415f 415e 415d 415c 5b c3')
    l('bad_anchor');h('48b8');q(0x8000000000000001);r('e9','done')
    while len(a.raw)%16:h('90')
    l('payload');a.raw.extend(payload)
    return a
def image(payload=bytes.fromhex('31c0c3')):
    if not payload or len(payload)>65536:raise ValueError('nonempty payload <=64KiB required')
    a=entry(payload)
    message='Project Zero OS R31-A: UEFI boot snapshot\r\n\0'.encode('utf-16-le')
    return package(a,message)

def package(a,message,extra=0):
    """Shared PE container. Optional zero-filled space follows the fixed map."""
    if extra<0 or extra>0x200000:raise ValueError('invalid additional data extent')
    rva_ro=align(TEXT+len(a.raw),4096)
    rva_data=align(rva_ro+len(message),4096)
    rva_map=rva_data+0x100
    data=bytearray(0x100);struct.pack_into('<Q',data,96,BASE+rva_data)
    data_vlen=len(data)+CAP+extra
    rva_reloc=align(rva_data+data_vlen,4096)
    reloc=struct.pack('<IIHH',rva_data,12,0xa060,0)
    a.labels.update(message=rva_ro,report=rva_data,anchor=rva_data+96,map=rva_map)
    text=a.finish()
    sections=[(b'.text',TEXT,len(text),text,0x60000020),(b'.rdata',rva_ro,len(message),message,0x40000040),(b'.data',rva_data,data_vlen,bytes(data),0xc0000040),(b'.reloc',rva_reloc,len(reloc),reloc,0x42000040)]
    headers=0x400
    cursor=headers; table=bytearray();body=bytearray()
    for name,rva,vsize,raw,flags in sections:
        size=align(len(raw),512)
        table.extend(struct.pack('<8sIIIIIIHHI',name,vsize,rva,size,cursor,0,0,0,0,flags))
        body.extend(raw);body.extend(bytes(size-len(raw)));cursor+=size
    dos=bytearray(0x80);dos[:2]=b'MZ';struct.pack_into('<I',dos,0x3c,len(dos))
    coff=struct.pack('<HHIIIHH',0x8664,len(sections),0,0,0,240,0x22)
    optional=bytearray(240)
    struct.pack_into('<HBBIIIIIQII',optional,0,0x20b,0,0,align(len(text),512),sum(align(len(s[3]),512) for s in sections[1:]),CAP+extra,TEXT,TEXT,BASE,4096,512)
    struct.pack_into('<HHHHHHI',optional,40,0,0,0,0,0,0,0)
    struct.pack_into('<IIIHHQQQQII',optional,56,align(rva_reloc+len(reloc),4096),headers,0,10,0x140,0x100000,0x10000,0x100000,0x10000,0,16)
    struct.pack_into('<II',optional,112+5*8,rva_reloc,len(reloc))
    hdr=bytes(dos)+b'PE\0\0'+coff+optional+table
    assert len(hdr)<=headers
    return hdr+bytes(headers-len(hdr))+body
def main():
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--payload',type=Path)
    args=p.parse_args()
    data=image(args.payload.read_bytes() if args.payload else bytes.fromhex('31c0c3'))
    args.output.write_bytes(data)
if __name__=='__main__':main()
