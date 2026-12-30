"""Independent byte-level host oracle for R31-M disposable provisioning.

No production emitter, media builder, native manager or VM runner imported.
No claim about physical power-loss atomicity of a firmware write-return.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from functools import lru_cache
import gzip
import hashlib
from pathlib import Path
import struct
import sys

SECTOR=512
SECTORS=131072
DISK_BYTES=SECTOR*SECTORS
IDENTITY=100000
OFFSET=IDENTITY*SECTOR
ZERO=bytes(SECTOR)
CLAIM_SECTOR=b'PZPROV01'+struct.pack('<Q',SECTORS-1)+bytes(496)
FINAL_SECTOR=b'PZRELID1'+struct.pack('<Q',SECTORS-1)+bytes(496)
CANON_SHA256='adce2ba914929f0668ef72e77be4c1da0e09dd931d82843fb24fe645e4c52c25'
BOOT_SHA256='54bb50ec67d9abee8c9c29bff141f338c76a34ad44af611a4a2e5301433aba90'
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'os31l'
CHUNK_BYTES=512*1024
CHUNK_COUNT=DISK_BYTES//CHUNK_BYTES


class Refused(ValueError):
    """Independent preflight does not permit writes."""


def require(condition,reason):
    if not condition:
        raise AssertionError(reason)


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def read_image(path):
    data=Path(path).read_bytes()
    return gzip.decompress(data) if data[:2]==b'\x1f\x8b' else data


def sector(image,lba):
    require(0<=lba<SECTORS,'sector bounds')
    return image[lba*SECTOR:(lba+1)*SECTOR]


@lru_cache(maxsize=1)
def canonical():
    """Previously published immutable deployment disk, pinned SHA-256."""
    value=read_image(BASE/'deployment.img.gz')
    require(len(value)==DISK_BYTES and sector(value,IDENTITY)==FINAL_SECTOR,
            'previous deployment geometry/identity')
    require(digest(value)==CANON_SHA256,'previous deployment digest')
    return value


def claimed_template(expected=None):
    value=canonical() if expected is None else expected
    require(len(value)==DISK_BYTES and sector(value,IDENTITY)==FINAL_SECTOR,
            'canonical final geometry/marker')
    return value[:OFFSET]+CLAIM_SECTOR+value[OFFSET+SECTOR:]


def claimed_target():
    """Fresh explicitly marked disposable VM target; no other data."""
    return bytes(OFFSET)+CLAIM_SECTOR+bytes(DISK_BYTES-OFFSET-SECTOR)


@dataclass(frozen=True)
class Pending:
    required:int
    present:int
    missing:int
    complete:bool


def preflight(image,expected=None):
    """Accept exact provisional identity + canonical-or-zero sectors only."""
    if len(image)!=DISK_BYTES:
        raise Refused(f'wrong disk geometry: {len(image)} bytes')
    if sector(image,IDENTITY)!=CLAIM_SECTOR:
        raise Refused('exact provisional identity required')
    target=canonical() if expected is None else expected
    require(len(target)==DISK_BYTES and sector(target,IDENTITY)==FINAL_SECTOR,
            'canonical geometry/marker')
    count=present=0
    for lba in range(SECTORS):
        if lba==IDENTITY:
            continue
        off=lba*SECTOR
        a,e=image[off:off+SECTOR],target[off:off+SECTOR]
        if e!=ZERO:
            count+=1
            if a==e:
                present+=1
                continue
        if a!=ZERO:
            raise Refused(f'noncanonical nonzero sector {lba}')
    return Pending(count,present,count-present,present==count)


def assert_unchanged(before,after,context='operation disk'):
    if before!=after:
        if len(before)!=len(after):
            raise AssertionError(f'{context}: length {len(before)} != {len(after)}')
        for off in range(0,len(before),SECTOR):
            b,a=before[off:off+SECTOR],after[off:off+SECTOR]
            if b!=a:
                raise AssertionError(f'{context}: changed LBA {off//SECTOR}; before={digest(b)} after={digest(a)}')
        raise AssertionError(f'{context}: changed bytes')
    return digest(after)


def assert_refused(before,after,expected=None):
    """Single-disk preflight failure; ambiguity tests instead compare all media."""
    try:
        preflight(before,expected)
    except Refused as exc:
        reason=str(exc)
    else:
        raise AssertionError('single-medium preflight should accept')
    assert_unchanged(before,after,f'refusal: {reason}')
    return reason


def assert_partial(before,after,expected=None):
    """No noncanonical or regressed sectors; provisional marker unchanged."""
    prev,now=preflight(before,expected),preflight(after,expected)
    require(now.present>=prev.present,'canonical sectors regressed')
    for lba in range(SECTORS):
        if lba==IDENTITY:
            continue
        off=lba*SECTOR
        a,b=before[off:off+SECTOR],after[off:off+SECTOR]
        if a!=ZERO and b!=a:
            raise AssertionError(f'previous canonical sector {lba} regressed')
    return now


def assert_layout_ready(before,after,expected=None):
    """After full readback/flush, entire provisional disk must be exact."""
    state=assert_partial(before,after,expected)
    require(state.complete,'provisional layout incomplete')
    assert_unchanged(claimed_template(expected),after,'provisional layout')
    return state


def assert_completed(before,after,expected=None):
    """After final marker publication exact previous deployment required."""
    preflight(before,expected)
    return assert_unchanged(canonical() if expected is None else expected,after,
                            'provisioned deployment')


def assert_interrupted(before,after,expected=None,*,publication_allowed=False):
    """Only exact published media or monotone provisional subset permitted."""
    target=canonical() if expected is None else expected
    if len(after)==DISK_BYTES and sector(after,IDENTITY)==FINAL_SECTOR:
        require(publication_allowed,'final marker before publication stage')
        assert_completed(before,after,target)
        return 'published'
    state=assert_partial(before,after,target)
    return 'ready' if state.complete else 'pending'


def planned_writes(before,expected=None):
    """Independent dirty-chunk order: ascending non-header, then chunk0."""
    preflight(before,expected)
    target=claimed_template(expected)
    return tuple(i for i in tuple(range(1,CHUNK_COUNT))+(0,)
                 if before[i*CHUNK_BYTES:(i+1)*CHUNK_BYTES]!=
                    target[i*CHUNK_BYTES:(i+1)*CHUNK_BYTES])


def expected_after_writes(before,count,expected=None,*,published=False):
    """Exact media after count completed chunk writes (not durability promise)."""
    chunks=planned_writes(before,expected)
    require(0<=count<=len(chunks),'write count')
    provisional=claimed_template(expected)
    result=bytearray(before)
    for i in chunks[:count]:
        off=i*CHUNK_BYTES
        result[off:off+CHUNK_BYTES]=provisional[off:off+CHUNK_BYTES]
    if published:
        require(count==len(chunks),'publication after all dirty writes')
        result[OFFSET:OFFSET+SECTOR]=FINAL_SECTOR
    return bytes(result)


def audit_layout(image):
    """Full digest, prior independent GPT/FAT parser, virgin release state."""
    require(digest(image)==CANON_SHA256,'canonical deployment digest')
    sys.path.insert(0,str(BASE))
    from release_oracle import audit_esp,inspect
    # Published R31-L only ships compressed boot media, not standalone
    # manager EFI. Recover manager bytes through its independently checked
    # FAT cluster chain and pin the previously published manager digest.
    boot_efi=extract_efi(image)
    require(digest(boot_efi)==BOOT_SHA256,'canonical EFI digest')
    boot_hash=audit_esp(image,boot_efi,deployment=True)
    state=inspect(image,((HERE.parent/'os31k/BOOTX64.EFI').read_bytes(),
                         (BASE/'RESIDENT-L.EFI').read_bytes()))
    require(state.virgin and state.identity_ok and state.selected is None and
            not any(state.slot_ok),'provisioned media must be virgin')
    return boot_hash


def extract_efi(image):
    """Extract BOOTX64.EFI without production media/build code."""
    require(len(image)==DISK_BYTES,'disk geometry')
    first,last=struct.unpack_from('<QQ',image,2*SECTOR+32)
    require(first==2048 and first<last<SECTORS-33,'ESP bounds')
    bpb=sector(image,first)
    bps,spc,reserved,fats=struct.unpack_from('<HBHB',bpb,11)
    fat_size=struct.unpack_from('<I',bpb,36)[0]
    root=struct.unpack_from('<I',bpb,44)[0]
    require((bps,spc,fats,root)==(SECTOR,1,2,2),'FAT geometry')
    fat=image[(first+reserved)*SECTOR:(first+reserved+fat_size)*SECTOR]
    data=first+reserved+fats*fat_size
    maxcluster=last-data+2
    used=set()
    def read_chain(cluster):
        result=bytearray()
        while True:
            require(2<=cluster<=maxcluster and cluster not in used,'FAT chain')
            used.add(cluster)
            result.extend(sector(image,data+cluster-2))
            require(cluster*4+4<=len(fat),'FAT entry bounds')
            cluster=struct.unpack_from('<I',fat,cluster*4)[0]&0x0fffffff
            if cluster>=0x0ffffff8:
                return bytes(result)
    def locate(cluster,name,is_directory):
        records=read_chain(cluster)
        hits=[records[i:i+32] for i in range(0,len(records),32)
              if records[i:i+11]==name]
        require(len(hits)==1,'unique EFI path entry')
        rec=hits[0]
        require(bool(rec[11]&16)==is_directory,'EFI entry type')
        index=struct.unpack_from('<H',rec,20)[0]<<16|struct.unpack_from('<H',rec,26)[0]
        size=struct.unpack_from('<I',rec,28)[0]
        return index,size
    efi,_=locate(root,b'EFI        ',True)
    boot,_=locate(efi,b'BOOT       ',True)
    file,size=locate(boot,b'BOOTX64 EFI',False)
    body=read_chain(file)
    require(size<=len(body) and not any(body[size:]),'EFI padding')
    return body[:size]


def audit_operation(operation,provision_efi):
    """Prior independent GPT/FAT parser for provisioning-operation medium."""
    sys.path.insert(0,str(BASE))
    from release_oracle import audit_esp
    return audit_esp(operation,provision_efi,deployment=False)


def audit_provision_pe(image):
    """Independent PE32+ layout and complete compressed-by-dedup template."""
    require(len(image)>=1024 and image[:2]==b'MZ','DOS header')
    pe=struct.unpack_from('<I',image,0x3c)[0]
    require(pe+24<=len(image) and image[pe:pe+4]==b'PE\0\0','PE header')
    machine,count,_,_,_,optional_size,flags=struct.unpack_from('<HHIIIHH',image,pe+4)
    require((machine,count,optional_size)==(0x8664,4,240) and flags&2,'native x86-64 executable')
    opt=pe+24
    require(struct.unpack_from('<H',image,opt)[0]==0x20b and struct.unpack_from('<H',image,opt+68)[0]==10,'PE32+ EFI application')
    require(struct.unpack_from('<II',image,opt+32)==(4096,512),'PE alignment')
    entry=struct.unpack_from('<I',image,opt+16)[0]
    image_size,header_size=struct.unpack_from('<II',image,opt+56)
    require(header_size==1024 and 0<image_size<=16*1024*1024,'PE size fields')
    table=opt+optional_size
    require(table+count*40<=header_size,'section table extent')
    sections={}
    last_rva,last_off=4096,header_size
    for i in range(count):
        name,vsize,rva,raw_size,off,_,_,_,_,attrs=struct.unpack_from('<8sIIIIIIHHI',image,table+40*i)
        name=name.rstrip(b'\0')
        require(name not in sections and off==last_off and not off%512 and not raw_size%512 and off+raw_size<=len(image),'section file extents')
        require(rva>=last_rva and not rva%4096 and rva+vsize<=image_size,'section virtual extents')
        require(attrs&0xa0000000!=0xa0000000,'writable-executable section')
        last_off,last_rva=off+raw_size,rva+vsize
        sections[name]=(vsize,rva,raw_size,off,attrs)
    require(last_off==len(image),'unaccounted PE overlay')
    require(set(sections)=={b'.text',b'.rdata',b'.data',b'.reloc'},'section set')
    require([sections[k][4] for k in (b'.text',b'.rdata',b'.data',b'.reloc')]==[0x60000020,0x40000040,0xc0000040,0x42000040],'section permissions')
    text=sections[b'.text']; require(text[1]<=entry<text[1]+text[0],'entry point')
    require(not any(image[text[3]+text[0]:text[3]+text[2]]),'text padding')
    vsize,rva,raw_size,off,_=sections[b'.rdata']
    require(vsize==raw_size and vsize>=SECTOR+2*SECTOR,'template length')
    ro=memoryview(image)[off:off+vsize]
    offsets=struct.unpack_from('<128I',ro)
    limit=vsize-2*SECTOR
    require(not (limit-SECTOR)%CHUNK_BYTES,'template chunk region alignment')
    required=set(range(SECTOR,limit,CHUNK_BYTES))
    require(set(offsets)==required,'every template chunk referenced and in bounds')
    require(len({bytes(ro[x:x+CHUNK_BYTES]) for x in required})==len(required),'template chunks deduplicated')
    require(ro[limit:limit+SECTOR]==CLAIM_SECTOR and ro[limit+SECTOR:]==FINAL_SECTOR,'embedded marker bytes')
    expected=memoryview(claimed_template())
    for i,x in enumerate(offsets):
        require(ro[x:x+CHUNK_BYTES]==expected[i*CHUNK_BYTES:(i+1)*CHUNK_BYTES],
                f'embedded chunk {i} mismatch')
    data_size,data_rva,data_raw,data_off,_=sections[b'.data']
    require(data_size>=0x82000 and data_raw<=data_size,'scratch capacity')
    reloc_size,reloc_rva,_,reloc_off,_=sections[b'.reloc']
    require(struct.unpack_from('<II',image,opt+112+5*8)==(reloc_rva,reloc_size) and reloc_size==12,'relocation directory')
    require(struct.unpack_from('<IIHH',image,reloc_off)==(data_rva,12,0xa080,0),'single data relocation')
    return (digest(image),len(required))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('disk',type=Path)
    parser.add_argument('--mode',choices=('preflight','final'),required=True)
    parser.add_argument('--operation',type=Path)
    parser.add_argument('--efi',type=Path)
    args=parser.parse_args()
    data=read_image(args.disk)
    if args.mode=='preflight':
        print(preflight(data),'sha256',digest(data))
    else:
        print('canonical virgin GPT/FAT verified; boot EFI:',audit_layout(data),
              'disk sha256:',digest(data))
    if args.operation:
        require(args.efi is not None,'provide operation EFI')
        print('operation GPT/FAT verified; EFI:',audit_operation(read_image(args.operation),args.efi.read_bytes()))


if __name__=='__main__':
    main()
