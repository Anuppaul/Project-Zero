"""Independent live ATA block oracle; no device emitter/fixture imports."""
import hashlib,stat,struct
from pathlib import Path
P=4096;SECTOR=512;N=4096;CTL=0x195000

def pattern(step,start):return bytes((start+offset*step)%256 for offset in range(SECTOR))
def sector(blob,n):return blob[n*SECTOR:(n+1)*SECTOR]
def sha(b):return hashlib.sha256(b).hexdigest()

def exact(actual,expected,name):
    assert len(actual)==len(expected),(name,len(actual),len(expected))
    if actual!=expected:
        i=next(i for i,(a,b) in enumerate(zip(actual,expected)) if a!=b)
        raise AssertionError((name,i,actual[i],expected[i]))

def identify(raw,count):
    assert len(raw)==P and not any(raw[SECTOR:])
    words=struct.unpack_from('<256H',raw)
    assert not words[0]&0x8000 and words[49]&0x200
    assert words[60]|words[61]<<16==count
    if words[106]&0xc000==0x4000:
        logical_words=(words[117]|words[118]<<16) if words[106]&0x1000 else 256
    else:logical_words=256
    assert logical_words==256 and words[83]&0x1000
    def text(a,b):return b''.join(struct.pack('>H',w) for w in words[a:b]).decode('ascii').strip()
    model=text(27,47);serial=text(10,20)
    assert model and serial
    return model,serial,words

def control(raw):
    assert raw[:8]==b'PZATA001' and not any(raw[128:P])
    return struct.unpack_from('<10Qq4Q',raw,8)

def media(g):
    path=Path(g.disk)
    assert stat.S_ISREG(path.stat().st_mode) and not path.is_symlink()
    return bytes(g.before),path.read_bytes()

def check(g,p):
    raw=g.memory(p+CTL,4*P)
    state,capacity,size,reads,writes,flushes,denied,commands,polls,status,result,mask,last,closed,dirty=control(raw[:P])
    assert (state,capacity,size,reads,writes,flushes,denied,commands,result,mask,last,closed,dirty)==(3,4096,512,7,2,1,8,11,-19,0xfff,9,1,0)
    assert 0<polls<=30*(1<<20)+256 and status&0xa9==0 and status&0x40,(polls,status)
    exact(raw[P:2*P],bytes(P),'closed transfer buffer')
    model,serial,words=identify(raw[2*P:3*P],N)
    before,after=media(g)
    assert len(before)==len(after)==N*SECTOR
    header=b'PZBLK001'+struct.pack('<QQQ',N,SECTOR,0x31415441445a50)+bytes(480)
    pat8=pattern(13,0x51);pat9=pattern(19,0xa7)
    assert sector(before,0)==header and sector(before,1)==pattern(17,3) and sector(before,N-1)==pattern(29,7)
    assert sector(before,8) in (bytes(SECTOR),pat8) and sector(before,9) in (bytes(SECTOR),pat9)
    evidence=b''.join((sector(before,0),sector(before,1),sector(before,N-1),sector(before,8),sector(before,9),pat8,pat9,bytes(SECTOR)))
    exact(raw[3*P:4*P],evidence,'all seven sector witnesses and pad')
    expected=bytearray(before);expected[8*SECTOR:9*SECTOR]=pat8;expected[9*SECTOR:10*SECTOR]=pat9
    exact(after,expected,'whole disposable raw disk while VM stopped')
    changed=[i for i in range(N) if sector(before,i)!=sector(after,i)]
    assert set(changed)<={8,9}
    if sector(before,8)==sector(before,9)==bytes(SECTOR):assert changed==[8,9]
    stats={entry.get('device'):entry['stats'] for entry in g.qmp('query-blockstats')}
    data_stats=stats['ide1-hd0'];boot_stats=stats['ide0-hd0']
    assert (data_stats['wr_bytes'],data_stats['wr_operations'],data_stats['flush_operations'],data_stats['failed_wr_operations'])==(1024,2,1,0)
    assert data_stats['rd_bytes']>=7*SECTOR and data_stats['rd_operations']>=7
    assert boot_stats['wr_bytes']==boot_stats['wr_operations']==0
    print(f'  independent QMP disk statistics: secondary {data_stats["wr_bytes"]} bytes / {data_stats["wr_operations"]} writes / {data_stats["flush_operations"]} flush, primary zero writes')
    print(f'PASS actual ATA IDENTIFY {model!r}/{serial!r}, LBA28 {capacity} x {size}, raw identify SHA256 {sha(raw[2*P:2*P+SECTOR])}')
    print(f'  exact native lifecycle closed; {reads} reads, {writes} writes, {flushes} flush, {denied} denied without extra commands, {commands} commands, {polls} status reads; exact 7 evidence sectors and all page padding')
    print(f'  whole 2MiB separate data disk compared before guest exit; changed sectors {changed}, before SHA256 {sha(before)}, after SHA256 {sha(after)}')
    return raw

def check_failure(g,p,kind):
    raw=g.memory(p+CTL,4*P)
    stats={entry.get('device'):entry['stats'] for entry in g.qmp('query-blockstats')}
    boot=stats['esp' if kind=='unsupported' else 'ide0-hd0']
    assert boot['wr_bytes']==boot['wr_operations']==0
    if kind in ('unsupported','absent'):
        assert 'ide1-hd0' not in stats
    else:
        disk=stats['ide1-hd0']
        assert disk['wr_bytes']==disk['wr_operations']==disk['flush_operations']==0
        assert disk['failed_wr_operations']==(1 if kind=='write_error' else 0)
    if kind=='unsupported':
        exact(raw,bytes(4*P),'unsupported PCI block untouched')
        if g.before is not None:
            before,after=media(g);exact(after,before,'unsupported disk unchanged')
        print('PASS unsupported PCI topology left all block RAM untouched')
        return
    if kind=='absent' and raw==bytes(4*P):
        assert g.before is None and not Path(g.disk).exists()
        dev=g.memory(p+0x192000,P)
        assert dev[:8]==b'PZDEV001' and struct.unpack_from('<QQq',dev,16)==(0,0,-19)
        print('PASS absent secondary: PCI secondary decode was not admitted, block region entirely untouched (no ATA I/O)')
        return
    state,capacity,size,reads,writes,flushes,denied,commands,polls,status,result,mask,last,closed,dirty=control(raw[:P])
    assert state==4 and writes==flushes==denied==closed==dirty==0 and 0<polls<=30*(1<<20)+256
    if kind=='absent':
        # Device absence is checked before IDENTIFY; bounded timeout is
        # allowed on nonresponding bus, but this QEMU absent drive gives 0.
        assert g.before is None and not Path(g.disk).exists()
        assert (capacity,size,reads,commands,result,mask,last)==(0,0,0,0,-19,0,0),(commands,result,status)
        assert status in (0,255)
        exact(raw[P:],bytes(3*P),'absent device memory untouched')
    else:
        before,after=media(g);exact(after,before,'entire failed disposable disk unchanged')
        if kind=='wrong_capacity':
            assert len(before)==(N-1)*SECTOR
            identify(raw[2*P:3*P],N-1)
            assert (capacity,size,reads,commands,result,mask,last)==(0,0,0,1,-22,0,0)
            exact(raw[P:2*P],bytes(P),'capacity refusal buffer')
            exact(raw[3*P:],bytes(P),'capacity refusal evidence')
        elif kind=='wrong_header':
            identify(raw[2*P:3*P],N)
            assert (capacity,size,reads,commands,result,mask,last)==(N,SECTOR,1,2,-22,1,0)
            assert sector(before,0)[:8]!=b'PZBLK001'
            exact(raw[P:2*P],sector(before,0)+bytes(P-SECTOR),'bad header input buffer')
            exact(raw[3*P:],bytes(P),'header refusal evidence')
        elif kind=='write_error':
            identify(raw[2*P:3*P],N)
            assert (capacity,size,reads,commands,result,mask,last)==(N,SECTOR,5,7,-5,0x3f,8),(capacity,size,reads,commands,result,mask,last,status)
            assert status&0x21 and not status&0x80
            exact(raw[P:2*P],pattern(13,0x51)+bytes(P-SECTOR),'failed write input buffer')
            initial=b''.join(sector(before,i) for i in (0,1,N-1,8,9))
            exact(raw[3*P:],initial+bytes(P-len(initial)),'write failure evidence')
        else:raise AssertionError(kind)
    print(f'PASS actual {kind} refusal: native FAULT status={status:#x} result={result}, issued {commands} commands, successful writes=0; evidence exact, no disk mutation')
