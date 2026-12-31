"""R33-G PE packaging, expanded zero-filled data extent; external tooling only."""
from build import struct,align,TEXT,BASE,CAP
def package(a,message,extra=0):
    """Shared PE container. Optional zero-filled space follows the fixed map."""
    if extra<0 or extra>0x420000:raise ValueError('invalid additional data extent')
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
