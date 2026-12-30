"""Independent external parser of GPT/FAT32 media; no import of the image builder."""
import gzip,hashlib,struct,sys,uuid,zlib
from pathlib import Path
S=512
def parse(raw):
    assert len(raw)%S==0 and len(raw)>=32*1024*1024
    n=len(raw)//S
    def sec(i,k=1):
        assert 0<=i<=n-k and k>0
        return raw[i*S:(i+k)*S]
    m=sec(0);assert m[-2:]==b'\x55\xaa'
    status,_,ptype,_,start,count=struct.unpack_from('<B3sB3sII',m,446)
    assert (status,ptype,start,count)==(0,0xee,1,n-1) and m[462:510]==bytes(48)
    def hdr(lba):
        h=sec(lba)
        sig,rev,size,c,res,me,other,first,last,guid,ent,ec,esize,ecrc=struct.unpack_from('<8sIIIIQQQQ16sQIII',h)
        assert sig==b'EFI PART' and rev==0x10000 and size==92 and res==0 and me==lba
        h=bytearray(h[:size]);h[16:20]=bytes(4);assert zlib.crc32(h)&0xffffffff==c
        assert 34<=first<=last<=n-34 and ec==128 and esize==128
        e=sec(ent,ec*esize//S);assert zlib.crc32(e)&0xffffffff==ecrc
        return other,first,last,guid,ent,e
    a,b=hdr(1),hdr(n-1)
    assert a[0]==n-1 and b[0]==1 and a[1:4]==b[1:4]
    assert a[4]==2 and b[4]==n-33 and a[5]==b[5]
    entries=a[5];assert entries[128:]==bytes(len(entries)-128)
    ptype,pguid,first,last,flags=struct.unpack_from('<16s16sQQQ',entries)
    assert uuid.UUID(bytes_le=ptype)==uuid.UUID('c12a7328-f81f-11d2-ba4b-00a0c93ec93b')
    assert a[1]<=first<=last<=a[2] and pguid!=bytes(16) and flags==0
    boot=sec(first);assert boot[510:512]==b'\x55\xaa'
    bps,spc,res,nfat,rootents,total16,media,fat16,spt,heads,hidden,total=struct.unpack_from('<HBHBHHBHHHII',boot,11)
    fatsize,extflags,fsver,root,info,backup=struct.unpack_from('<IHHIHH',boot,36)
    assert (bps,spc,nfat,rootents,total16,media,fat16,hidden,total)==(512,1,2,0,0,0xf8,0,first,last-first+1)
    assert extflags==fsver==0 and res>backup+info and root==2 and info==1
    assert boot==sec(first+backup)
    fs=sec(first+info);assert fs==sec(first+backup+info)
    assert struct.unpack_from('<I',fs)[0]==0x41615252 and struct.unpack_from('<I',fs,484)[0]==0x61417272 and struct.unpack_from('<I',fs,508)[0]==0xaa550000
    fat=sec(first+res,fatsize);assert fat==sec(first+res+fatsize,fatsize)
    nclu=(total-res-nfat*fatsize)//spc
    assert nclu>=65525 and len(fat)//4>=nclu+2
    ft=struct.unpack('<'+'I'*(len(fat)//4),fat)
    mask=0xfffffff
    assert ft[0]&mask==0xffffff8 and ft[1]&mask>=0xffffff8
    alloc={i for i in range(2,nclu+2) if ft[i]&mask}
    free=struct.unpack_from('<I',fs,488)[0]
    hint=struct.unpack_from('<I',fs,492)[0]
    assert free==nclu-len(alloc) and 2<=hint<nclu+2 and ft[hint]&mask==0
    data_first=first+res+nfat*fatsize
    def chain(c):
        seen=set()
        while True:
            assert 2<=c<nclu+2 and c not in seen and c in alloc
            seen.add(c);yield c,sec(data_first+(c-2)*spc,spc)
            nxt=ft[c]&mask
            if nxt>=0xffffff8:return
            c=nxt
    consumed=set()
    def content(c):
        data=bytearray()
        for id,b in chain(c):
            assert id not in consumed;consumed.add(id);data.extend(b)
        return bytes(data)
    def find(c,name,attr):
        for off in range(0,len(d:=content(c)),32):
            e=d[off:off+32]
            if not e[0]:break
            if e[:11]==name:
                assert e[11]==attr
                cluster=(struct.unpack_from('<H',e,20)[0]<<16)|struct.unpack_from('<H',e,26)[0]
                size=struct.unpack_from('<I',e,28)[0]
                return cluster,size
        raise AssertionError('directory member not found: '+repr(name))
    efi,size=find(root,b'EFI        ',0x10);assert size==0
    bootdir,size=find(efi,b'BOOT       ',0x10);assert size==0
    file,size=find(bootdir,b'BOOTX64 EFI',0x20)
    data=content(file)
    assert size>0 and size<=len(data) and len(data)-size<512 and not any(data[size:]) and consumed==alloc
    return data[:size],(n,first,last,nclu,len(alloc))
def main():
    disk=Path(sys.argv[1]);efi=Path(sys.argv[2])
    with gzip.open(disk,'rb') as f:
        data=f.read(128*1024*1024+1)
    result,meta=parse(data);expected=efi.read_bytes();assert result==expected
    print('PASS independent GPT primary+backup CRC and partition, FAT32 mirrored FAT+FSInfo, allocation chain, exact EFI/BOOT/BOOTX64.EFI payload')
    print('Sectors=%d ESP=%d..%d clusters=%d allocated=%d'%meta)
    print('Image SHA256',hashlib.sha256(data).hexdigest())
    print('EFI SHA256',hashlib.sha256(result).hexdigest())
if __name__=='__main__':main()
