"""Independent read-only R31-L release-disk/transaction oracle (host Python).

Does not import the production byte emitter, media builder, native manager,
or VM runner.  Expected payloads must be independently supplied immutable EFI
files.  Phase comparisons concern externally observed bytes, not power-loss
atomicity of an unflushed physical disk.
"""
from __future__ import annotations

import argparse
import binascii
from dataclasses import dataclass
import gzip
import hashlib
from pathlib import Path
import struct
import uuid

SECTOR = 512
DISK_BYTES = 64 * 1024 * 1024
SECTORS = DISK_BYTES // SECTOR
IDENTITY = 100000
META = (100001, 100002)
SLOTS = (100016, 104112)
SLOT_BYTES = 2 * 1024 * 1024
MASK64 = (1 << 64) - 1
MAXGEN = (1 << 63) - 1
MAGIC = b'PZREL001'
IDENTITY_SECTOR = b'PZRELID1' + struct.pack('<Q', SECTORS-1) + bytes(496)
RELEASE_TYPE = uuid.UUID('505a5245-4c45-4153-8000-000000000001')
RELEASE_PART = uuid.UUID('505a4f53-0031-4001-8000-000000000004')
ESP_TYPE = uuid.UUID('c12a7328-f81f-11d2-ba4b-00a0c93ec93b')

class Refused(ValueError):
    """Reference state rejects a requested transition."""


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def read_image(path):
    blob = Path(path).read_bytes()
    if blob[:2] == b'\x1f\x8b':
        blob = gzip.decompress(blob)
    require(len(blob) == DISK_BYTES, f'wrong media length: {len(blob)}')
    return blob


def sector(image, lba):
    return image[lba*SECTOR:(lba+1)*SECTOR]


def slot(image, version):
    require(version in (1, 2), 'unknown slot version')
    first = SLOTS[version-1]*SECTOR
    return image[first:first+SLOT_BYTES]


def padded_payload(payload):
    require(0 < len(payload) <= SLOT_BYTES, 'payload length')
    return payload + bytes(SLOT_BYTES-len(payload))


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def fnv1a(blob):
    result = 0xcbf29ce484222325
    for value in blob:
        result ^= value
        result = (result * 0x100000001b3) & MASK64
    return result


@dataclass(frozen=True)
class Record:
    generation: int
    active: int
    previous: int
    copy: int


def decode(raw, index):
    """Return (validated structurally legal record, rejection reason)."""
    require(len(raw) == SECTOR and index in (0, 1), 'record input')
    if not any(raw):
        return None, 'blank'
    if raw[:8] != MAGIC:
        return None, 'magic'
    generation, active, previous, ng, na, np, copy, checksum = struct.unpack_from('<8Q', raw, 8)
    if not 0 < generation <= MAXGEN:
        return None, 'generation'
    if (ng, na, np) != tuple(v ^ MASK64 for v in (generation, active, previous)):
        return None, 'complement'
    if copy != index or copy != (generation-1) % 2:
        return None, 'copy'
    if generation == 1:
        if (active, previous) != (1, 0):
            return None, 'initial pair'
    elif active not in (1, 2) or previous != 3-active:
        return None, 'version pair'
    if checksum != fnv1a(raw[:64]):
        return None, 'checksum'
    if any(raw[72:]):
        return None, 'padding'
    return Record(generation, active, previous, index), 'valid'


def encode(record):
    values = (record.generation, record.active, record.previous)
    prefix = MAGIC + struct.pack('<7Q', *values, *(v ^ MASK64 for v in values), record.copy)
    raw = prefix + struct.pack('<Q', fnv1a(prefix)) + bytes(440)
    require(decode(raw, record.copy) == (record, 'valid'), 'illegal oracle record')
    return raw


@dataclass(frozen=True)
class State:
    records: tuple
    slot_ok: tuple
    selected: Record | None
    virgin: bool
    identity_ok: bool


def inspect(image, payloads):
    """Independently examine both metadata copies and both complete slots."""
    require(len(image) == DISK_BYTES, 'wrong disk size')
    require(len(payloads) == 2, 'two pinned EFI payloads required')
    actual = tuple(slot(image, i) == padded_payload(payloads[i-1]) for i in (1, 2))
    records = tuple(decode(sector(image, lba), idx) for idx, lba in enumerate(META))
    identity_ok = sector(image, IDENTITY) == IDENTITY_SECTOR
    viable = [r for r, _ in records if r is not None and actual[r.active-1]]
    selected = max(viable, key=lambda r: r.generation, default=None) if identity_ok else None
    return State(records, actual, selected,
                 all(not any(sector(image,lba)) for lba in META), identity_ok)


def planned(image, payloads, mode):
    """Reference plan: produce exact pending record, payload slot or refusal."""
    if mode not in (1, 2, 3):
        raise Refused('operation')
    state = inspect(image, payloads)
    if not state.identity_ok:
        raise Refused('media identity')
    if mode == 1:
        if not state.virgin:
            raise Refused('not virgin')
        return Record(1,1,0,0), 1
    old = state.selected
    if old is None:
        raise Refused('no eligible committed state')
    if any(r is not None and r.generation > old.generation for r, _ in state.records):
        raise Refused('fallback from newer corrupt payload is read-only')
    if old.generation == MAXGEN:
        raise Refused('generation exhausted')
    if mode == 2:
        if old.active != 1:
            raise Refused('update requires version 1 active')
        version, written = 2, 2
    else:
        if not old.previous or not state.slot_ok[old.previous-1]:
            raise Refused('previous payload unavailable')
        version, written = old.previous, None
    generation = old.generation + 1
    return Record(generation,version,old.active,(generation-1)%2), written


def expected_after(image, payloads, mode, phase=6):
    """Predict complete write effects through native phase 1..6 (or phase 0).

    A refused operation leaves every byte unchanged and raises Refused here;
    assert_refused() is the explicit fail-closed checker.
    Phase 1/4 means firmware write returned, not necessarily durable media.
    """
    require(phase in range(7), 'unknown phase')
    record, written = planned(image, payloads, mode)
    expected = bytearray(image)
    if written and phase >= 1:
        off = SLOTS[written-1]*SECTOR
        expected[off:off+SLOT_BYTES] = padded_payload(payloads[written-1])
    if phase >= 4:
        off = META[record.copy]*SECTOR
        expected[off:off+SECTOR] = encode(record)
    return expected


def assert_equal_image(expected, observed, context='disk'):
    require(len(expected) == len(observed) == DISK_BYTES, 'media length')
    if expected != observed:
        for lba in range(SECTORS):
            if sector(expected,lba) != sector(observed,lba):
                raise AssertionError(f'{context}: first differing sector {lba}: expected sha256={digest(sector(expected,lba))}, observed sha256={digest(sector(observed,lba))}')
        raise AssertionError(f'{context}: mismatch')


def assert_transition(before, after, payloads, mode, phase=6):
    assert_equal_image(expected_after(before,payloads,mode,phase),after,
                       f'transition mode {mode}, phase {phase}')
    return inspect(after,payloads)


def assert_boot(before, after, payloads, version):
    """Check every byte of a read-only boot and candidate availability.

    version=None denotes fail-closed boot refusal; actual guest execution or
    refusal must additionally be observed by the independent VM harness.
    """
    state=inspect(before,payloads)
    chosen=state.selected.active if state.selected else None
    require(chosen==version, f'boot candidate: expected {version}, selected {chosen}')
    assert_equal_image(before,after,'boot media read-only')
    return state


def assert_refused(before, after, payloads, mode):
    require(mode in (1,2,3),'assert_refused applies only to mutations')
    try:
        planned(before,payloads,mode)
    except Refused as exc:
        reason = str(exc)
    else:
        raise AssertionError(f'oracle expected mode {mode} to succeed')
    assert_equal_image(before,after,f'refused mode {mode}: {reason}')
    return reason


def audit_gpt(image, deployment=True):
    """Independent GPT/partition integrity and raw release-region bounds."""
    require(len(image) == DISK_BYTES,'disk size')
    mbr = sector(image,0)
    require(mbr[510:] == b'\x55\xaa' and mbr[446] == 0 and mbr[450] == 0xee and not any(mbr[462:510]),'protective MBR')
    require(struct.unpack_from('<II',mbr,454) == (1,SECTORS-1),'protective extent')
    pair = []
    for lba, partner, entries_lba in ((1,SECTORS-1,2),(SECTORS-1,1,SECTORS-33)):
        raw = sector(image,lba)
        (magic, revision, size, crc, reserved, me, alternate, first, last, guid,
         table_lba, count, entry_size, table_crc) = struct.unpack_from('<8sIIIIQQQQ16sQIII',raw)
        require((magic,revision,size,reserved,me,alternate,first,last,table_lba,count,entry_size) ==
                (b'EFI PART',0x10000,92,0,lba,partner,34,SECTORS-34,entries_lba,128,128),'GPT header fields')
        header = bytearray(raw[:92]); header[16:20] = bytes(4)
        require(binascii.crc32(header) == crc,'GPT header CRC')
        table = image[table_lba*SECTOR:table_lba*SECTOR+count*entry_size]
        require(binascii.crc32(table) == table_crc,'GPT entry table CRC')
        pair.append((guid,table))
    require(pair[0] == pair[1] and any(pair[0][0]), 'GPT mirror mismatch or missing disk GUID')
    table = pair[0][1]
    typ, part, esp_first, esp_last, attrs = struct.unpack_from('<16s16sQQQ',table)
    require(uuid.UUID(bytes_le=typ) == ESP_TYPE and esp_first == 2048 and attrs == 0 and any(part), 'ESP fields')
    if deployment:
        typ, part, begin, end, attrs = struct.unpack_from('<16s16sQQQ',table,128)
        require((uuid.UUID(bytes_le=typ),uuid.UUID(bytes_le=part),begin,end,attrs) ==
                (RELEASE_TYPE,RELEASE_PART,IDENTITY,112303,0),'release partition')
        require(esp_last == IDENTITY-1 and not any(table[256:]), 'partition disjointness')
        require(begin <= min(META) <= max(META) < min(SLOTS) and SLOTS[0]+SLOT_BYTES//SECTOR == SLOTS[1]
                and SLOTS[1]+SLOT_BYTES//SECTOR-1 <= end, 'slot extents')
        require(sector(image,IDENTITY) == IDENTITY_SECTOR, 'release identity')
    else:
        require(esp_last == SECTORS-34 and not any(table[128:]), 'single ESP extent')
    return esp_first,esp_last


def audit_esp(image, boot_efi, deployment=True):
    """Independently follow actual FAT32 cluster chains and EFI directories."""
    first,last = audit_gpt(image,deployment)
    bpb = sector(image,first)
    require(bpb[510:] == b'\x55\xaa' and bpb == sector(image,first+6),'FAT32 BPB mirrors')
    bps,spc,reserved,fats = struct.unpack_from('<HBHB',bpb,11)
    total,fat_size = struct.unpack_from('<II',bpb,32)
    root = struct.unpack_from('<I',bpb,44)[0]
    require((bps,spc,reserved,fats,root,total) == (512,1,32,2,2,last-first+1),'FAT32 geometry')
    require(struct.unpack_from('<I',bpb,28)[0] == first and struct.unpack_from('<HHHH',bpb,40) == (0,0,2,0),'FAT32 flags or root')
    data = first+reserved+fats*fat_size
    maxcluster = last-data+2
    require(fat_size*128 > maxcluster and maxcluster-1>=65525,'FAT32 coverage')
    require(struct.unpack_from('<HH',bpb,48)==(1,6),'FAT32 FSInfo location')
    fsinfo=sector(image,first+1)
    require(fsinfo==sector(image,first+7) and struct.unpack_from('<I',fsinfo)[0]==0x41615252 and struct.unpack_from('<II',fsinfo,484)[0]==0x61417272 and struct.unpack_from('<I',fsinfo,508)[0]==0xaa550000,'FAT32 FSInfo mirrors/signature')
    fat = image[(first+reserved)*SECTOR:(first+reserved+fat_size)*SECTOR]
    require(fat == image[(first+reserved+fat_size)*SECTOR:data*SECTOR],'FAT32 mirrors')
    require(struct.unpack_from('<II',fat)==(0x0ffffff8,0xffffffff),'FAT32 reserved entries')
    allocated={i for i in range(2,maxcluster+1) if struct.unpack_from('<I',fat,i*4)[0]&0x0fffffff}
    free,hint=struct.unpack_from('<II',fsinfo,488)
    require(free==maxcluster-1-len(allocated) and 2<=hint<=maxcluster and hint not in allocated,'FAT32 FSInfo free count')
    used = set()
    def chain(start):
        out = bytearray()
        cluster = start
        while True:
            require(2 <= cluster <= maxcluster and cluster not in used,'invalid/cyclic/aliased cluster')
            used.add(cluster)
            out += sector(image,data+cluster-2)
            cluster = struct.unpack_from('<I',fat,cluster*4)[0]&0x0fffffff
            if cluster >= 0x0ffffff8:
                return bytes(out)
    def locate(dir_cluster,name,directory):
        contents = chain(dir_cluster)
        records = [contents[i:i+32] for i in range(0,len(contents),32)]
        matches = [r for r in records if r[:11] == name]
        require(len(matches)==1,'missing/duplicate EFI path entry')
        rec=matches[0]
        require(bool(rec[11]&16)==directory,'FAT32 entry type')
        cluster=struct.unpack_from('<H',rec,26)[0] | struct.unpack_from('<H',rec,20)[0]<<16
        return cluster,struct.unpack_from('<I',rec,28)[0]
    efi,_=locate(root,b'EFI        ',True)
    boot,_=locate(efi,b'BOOT       ',True)
    file,size=locate(boot,b'BOOTX64 EFI',False)
    raw=chain(file)
    require(size == len(boot_efi) and raw[:size] == boot_efi and not any(raw[size:]),'EFI file or padding mismatch')
    require(len(raw)==((size+511)//512)*512 and used==allocated,'EFI allocation length or unaccounted clusters')
    return digest(boot_efi)



def audit_manager_pe(image, payloads):
    """Independent PE32+ bounds, section permissions and pinned payload bytes."""
    require(len(image)>=1024 and image[:2]==b'MZ','DOS header')
    pe=struct.unpack_from('<I',image,0x3c)[0]
    require(pe+24 <= len(image) and image[pe:pe+4]==b'PE\0\0','PE header')
    machine,count,_,_,_,optional_size,flags=struct.unpack_from('<HHIIIHH',image,pe+4)
    require((machine,count,optional_size)==(0x8664,4,240) and flags&2,'native x86-64 executable')
    opt=pe+24
    require(struct.unpack_from('<H',image,opt)[0]==0x20b and struct.unpack_from('<H',image,opt+68)[0]==10,'PE32+ EFI application')
    require(struct.unpack_from('<II',image,opt+32)==(4096,512),'PE section/file alignment')
    entry=struct.unpack_from('<I',image,opt+16)[0]
    image_size,header_size=struct.unpack_from('<II',image,opt+56)
    require(header_size==1024 and 0 < image_size <= 16*1024*1024,'PE size fields')
    base=opt+optional_size
    require(base+count*40<=header_size,'section table extent')
    sections={}
    last_rva,last_off=4096,header_size
    for i in range(count):
        name,vsize,rva,raw_size,off,_,_,_,_,attrs=struct.unpack_from('<8sIIIIIIHHI',image,base+40*i)
        name=name.rstrip(b'\0')
        require(name not in sections and off==last_off and off+raw_size<=len(image) and not off%512 and not raw_size%512,'section file extents')
        require(rva>=last_rva and not rva%4096 and rva+vsize<=image_size,'section virtual extents')
        require(attrs&0xa0000000 != 0xa0000000,'writable executable section')
        last_off=off+raw_size;last_rva=rva+vsize
        sections[name]=(vsize,rva,raw_size,off,attrs)
    require(last_off==len(image),'unaccounted PE overlay')
    require(set(sections)=={b'.text',b'.rdata',b'.data',b'.reloc'},'section set')
    require(sections[b'.text'][4]==0x60000020 and sections[b'.rdata'][4]==0x40000040 and sections[b'.data'][4]==0xc0000040 and sections[b'.reloc'][4]==0x42000040,'section permissions')
    t=sections[b'.text'];require(t[1]<=entry<t[1]+t[0],'entry point in text')
    size,rva,raw_size,off,_=sections[b'.rdata']
    expected=b''.join(padded_payload(p) for p in payloads)
    require(size==raw_size==len(expected) and image[off:off+size]==expected,'exact immutable payload pair')
    data_size,data_rva,data_raw,data_off,_=sections[b'.data']
    require(data_size>=0x202000 and data_raw<=data_size,'scratch context capacity')
    reloc_size,reloc_rva,_,reloc_off,_=sections[b'.reloc']
    declared=struct.unpack_from('<II',image,opt+112+5*8)
    require(declared==(reloc_rva,reloc_size) and reloc_size==12,'relocation directory')
    require(struct.unpack_from('<IIHH',image,reloc_off)==(data_rva,12,0xa080,0),'single data relocation')
    return digest(image)


def main():
    here=Path(__file__).resolve().parent
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',type=Path)
    p.add_argument('--v1',type=Path,default=here.parent/'os31k/BOOTX64.EFI')
    p.add_argument('--v2',type=Path,default=here/'RESIDENT-L.EFI')
    p.add_argument('--boot-efi',type=Path,help='also verify GPT/FAT32 and exact file content')
    p.add_argument('--control',action='store_true',help='control image, no release partition')
    a=p.parse_args()
    image=read_image(a.image)
    if a.boot_efi:
        print('verified ESP EFI sha256',audit_esp(image,a.boot_efi.read_bytes(),not a.control))
    elif not a.control:
        print('verified ESP/release partition bounds',audit_gpt(image))
    payloads=(a.v1.read_bytes(),a.v2.read_bytes())
    state=inspect(image,payloads)
    for i,(record,reason) in enumerate(state.records):
        print('metadata',i,record,reason,'sha256',digest(sector(image,META[i])))
    for i,ok in enumerate(state.slot_ok,1):
        print('slot',i,'exact' if ok else 'different','sha256',digest(slot(image,i)))
    print('identity',state.identity_ok,'virgin',state.virgin,'selected',state.selected,'disk SHA256',digest(image))

if __name__ == '__main__':
    main()
