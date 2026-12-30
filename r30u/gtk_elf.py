"""External x86-64 ELF layout for a GTK host. No assembled or compiled input."""
import struct

def pack(image, imports, slots):
    # Dynamic loader resolves only explicit host imports. Direct relative calls
    # address the read-only-after-relocation table. Mutable state is separate.
    libs = ['libgtk-3.so.0','libgobject-2.0.so.0','libglib-2.0.so.0','libpango-1.0.so.0','libgdk-3.so.0','libc.so.6','libcairo.so.2']
    interp = b'/lib64/ld-linux-x86-64.so.2\0'
    base = 0x400000
    start = 8192
    page = lambda n:(n+4095)&~4095
    relro = page(start+len(image.b))
    data = relro+4096
    ro = start+image.labels["native_ro_start"]
    assert ro%4096==0 and start<ro<relro
    phnum = 9
    blob = bytearray(64+56*phnum)
    def put(block, align=8):
        blob.extend(bytes((-len(blob))%align))
        pos = len(blob)
        blob.extend(block)
        return pos
    ip = put(interp)
    strings = bytearray(b'\0')
    def intern(s):
        index = len(strings)
        strings.extend(s.encode('ascii')+b'\0')
        return index
    names = [intern(s) for s in libs]
    symbols = bytearray(24)
    relas = bytearray()
    for i,name in enumerate(imports):
        symbols.extend(struct.pack('<IBBHQQ',intern(name),0x12,0,0,0,0))
        relas.extend(struct.pack('<QQq',base+relro+i*8,((i+1)<<32)|6,0))
        image.labels['@'+name] = relro+i*8-start
    for name,offset in slots.items():
        image.labels[name] = data+offset-start
    st,sy,re = put(strings),put(symbols),put(relas)
    # One SysV bucket. Undefined imports are resolved from the host libraries.
    count=len(imports)+1
    hashes=put(struct.pack('<III',1,count,0)+bytes(4*count))
    dyn = [(1,i) for i in names]+[(4,base+hashes),(5,base+st),(10,len(strings)),
           (6,base+sy),(11,24),(7,base+re),(8,len(relas)),(9,24),(24,0),(0,0)]
    table=b''.join(struct.pack('<QQ',tag,value) for tag,value in dyn)
    assert len(blob)<=start and len(imports)*8+len(table)<=4096
    blob.extend(bytes(start-len(blob)))
    blob.extend(image.finish())
    blob.extend(bytes(relro-len(blob)+len(imports)*8))
    dp=put(table)
    blob.extend(bytes(data-len(blob)))
    def ph(kind, flags, pos, n, mem=None, align=4096):
        return struct.pack('<II6Q',kind,flags,pos,base+pos,base+pos,n,n if mem is None else mem,align)
    headers = [
        ph(6,4,64,56*phnum,align=8), ph(3,4,ip,len(interp),align=1),
        ph(1,4,0,start), ph(1,5,start,ro-start), ph(1,4,ro,relro-ro),
        ph(1,6,relro,4096,4096+0xa0000), ph(2,6,dp,len(table),align=8),
        ph(0x6474e552,4,relro,4096,align=1),ph(0x6474e551,6,0,0,align=16)]
    blob[:64]=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01',2,62,1,base+start,64,0,0,64,56,phnum,0,0,0)
    blob[64:64+56*phnum]=b''.join(headers)
    return bytes(blob)
