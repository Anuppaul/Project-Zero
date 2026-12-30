"""Independent actual VM replay and ATA admission/lifecycle verifier."""
import contextlib, hashlib, struct, time
import fixture as f
import vm_check as v

C=0x195000
B=0x196000
F=0x19c000
ACTIVE=0x19d000
MASK=(1<<64)-1
ROOT=(1,0,b'',b'')
GEN2=[ROOT,(1,1,b'docs',b''),(1,1,b'tmp',b''),(2,2,b'alpha',bytes(range(192))),
      (2,2,b'draft',b'draft'),(1,2,b'sub',b''),(2,6,b'leaf',b'leaf'),(2,3,b'empty',b'')]
GEN3=[ROOT,(1,1,b'docs',b''),(1,1,b'tmp',b''),(2,3,b'renamed',bytes(255-i for i in range(192))),
      (2,1,b'notes',b'Project Zero'),(1,2,b'sub',b''),(2,6,b'leaf',b'leaf'),(2,3,b'empty',b'')]
EXPECTED=f.put_snapshot(f.put_snapshot(f.make(),1,2,GEN2),0,3,GEN3)


def sha(raw):return hashlib.sha256(raw).hexdigest()
def exact(got,want):
    assert len(got)==len(want)
    if got!=want:
        i=next(i for i,(a,b) in enumerate(zip(got,want)) if a!=b)
        raise AssertionError(('byte mismatch',i,got[i],want[i]))
def block(g,p):
    return struct.unpack('<8s15Q',g.memory(p+C,128))
def fs(g,p):
    return struct.unpack('<8s11Q',g.memory(p+F,96))
def stats(g):
    rows={x.get('device'):x['stats'] for x in g.qmp('query-blockstats')}
    assert rows['ide0-hd0']['wr_bytes']==rows['ide0-hd0']['wr_operations']==0
    d=rows['ide1-hd0']
    return tuple(d[k] for k in ('wr_bytes','wr_operations','flush_operations','failed_wr_operations'))
def inspect_disk(raw):
    r=f.parse_volume(raw)
    assert r['state']=='valid' and r['reserved_clean'] and r['selected']['generation']==3
    assert [(s['status'],s['generation']) for s in r['slots']]==[('valid',3),('valid',2)]
    exact(raw,EXPECTED)


def boot(initial,ready,writes,flushes):
    with contextlib.closing(v.Guest(256,False,initial=initial)) as g:
        start=time.perf_counter()
        marker=g.wait();g.qmp('stop')
        assert marker[:8]==(b'PZLIVE02' if ready else b'PZFAIL02'),marker
        regs=g.regs();p=regs['R15']
        b=block(g,p);s=fs(g,p)
        assert b[0]==b'PZATA001' and b[2:4]==(4096,512) and b[12]==3
        assert b[5:7]==(writes,flushes),b
        assert stats(g)==(writes*512,writes,flushes,0)
        if ready:
            assert s[:4]==(b'PZFS0001',1,3,0),s
            exact(g.memory(p+ACTIVE,4096),f.encode_body(3,GEN3)+bytes(1536))
            exact(g.memory(p+0x198000,4096),f.sector_zero()+bytes(3584))
            inspect_disk(g.disk.read_bytes())
        else:
            assert regs['HLT']==1 and s[1]==2 and s[2]==0
            exact(g.disk.read_bytes(),initial)
        exact((g.base/'esp.img').read_bytes(),v.c.IMG)
        raw=g.finished_disk()
        if ready:inspect_disk(raw)
        else:exact(raw,initial)
        print(f'  actual QEMU disk SHA256={sha(raw)}, writes={writes}, flushes={flushes}, ATA commands={b[8]}, elapsed={time.perf_counter()-start:.3f}s')
        return raw


def replay():
    blank=f.make();assert f.parse_volume(blank)['state']=='blank'
    raw=boot(blank,True,21,9);exact(raw,EXPECTED)
    print('PASS blank volume -> exact independent 2MiB generation 2/3 snapshots')
    exact(boot(raw,True,0,0),raw)
    print('PASS cold reboot: no writes/flush, disk byte-for-byte unchanged')
    torn=bytearray(raw);torn[16*512+16]^=1
    r=f.parse_volume(torn)
    assert r['selected']['generation']==2 and r['slots'][0]['status']=='dirty_invalid'
    exact(boot(bytes(torn),True,7,3),raw)
    print('PASS torn newest commit: older generation 2 selected, exact generation 3 restored')
    malformed=bytearray(f.encode_body(3,GEN3))
    malformed[512+4*256+32:512+4*256+37]=b'/otes'
    resealed=f.put_snapshot(raw,0,3,body=malformed)
    r=f.parse_volume(resealed)
    assert r['selected']['generation']==2 and r['slots'][0]['reason']=='record name'
    exact(boot(resealed,True,7,3),raw)
    print('PASS resealed semantic corruption: older generation 2 selected, exact repair')
    dirty=bytearray(blank);dirty[17*512]=1
    assert f.parse_volume(dirty)['state']=='invalid'
    exact(boot(bytes(dirty),False,0,0),dirty)
    print('PASS dirty invalid no-valid volume refused without mutation')
    both=bytearray(raw)
    both[16*512:17*512]=bytes(512);both[32*512:33*512]=bytes(512)
    assert f.parse_volume(both)['state']=='invalid'
    exact(boot(bytes(both),False,0,0),both)
    print('PASS two dirty uncommitted bodies refused without mutation')


def reg_write(g,index,value):
    assert g.remote(f'P{index:x}='+(value&MASK).to_bytes(8,'little').hex())=='OK'


def breakpoint(g,pc):
    assert g.remote(f'Z1,{pc:x},1')=='OK'
    assert g.remote('c').startswith('T05')
    assert g.remote(f'z1,{pc:x},1')=='OK'
    assert g.regs()['RIP']==pc


def ata_policy():
    # Locate exact native entries via the reproducible byte-layout labels,
    # requiring a byte-for-byte match to the actual booted EFI image.
    import layout
    image,labels=layout.image();exact(image,v.c.EFI)
    pe=struct.unpack_from('<I',image,60)[0]
    base=struct.unpack_from('<Q',image,pe+48)[0]
    pcs={name:base+rva for name,rva in labels.items()}
    with contextlib.closing(v.Guest(256,True,initial=EXPECTED)) as g:
        assert 'qXfer:features:read+' in g.remote('qSupported')
        assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
        assert g.remote('?').startswith('T05')
        # This disposable guest is stopped before ready. All native FS work
        # is complete; invoke real ATA routines, not an emulated I/O model.
        pc=pcs['fs_ready'];breakpoint(g,pc)
        regs=g.regs();p=regs['R15'];rsp=regs['RSP']
        assert regs['CPL']==0 and regs['CR3']==p+0x123000
        assert block(g,p)[1]==2
        exact(g.disk.read_bytes(),EXPECTED)
        assert stats(g)==(0,0,0,0)
        calls=0
        def call(name,lba,result):
            nonlocal calls
            before=g.regs()
            assert before['RSP']==rsp and before['RIP']==pc
            slot=rsp-8;old=g.memory(slot,8)
            assert g.remote(f'M{slot:x},8:'+pc.to_bytes(8,'little').hex())=='OK'
            reg_write(g,7,slot);reg_write(g,0,lba);reg_write(g,16,pcs[name])
            assert g.regs()['RIP']==pcs[name]
            breakpoint(g,pc)
            after=g.regs()
            assert after['RSP']==rsp and after['RAX']==(result&MASK),(name,lba,after)
            assert all(after[k]==before[k] for k in ('RBX','RBP','R12','R13','R14','R15','CR0','CR3'))
            assert not (after['RFL']^before['RFL'])&0x600
            assert g.remote(f'M{slot:x},8:'+old.hex())=='OK'
            calls+=1
        def denied(name,lba,result):
            before=block(g,p);oldbuf=g.memory(p+B,4096);oldstats=stats(g)
            call(name,lba,result)
            after=block(g,p)
            expect=list(before);expect[7]+=1;expect[11]=result&MASK
            assert after==tuple(expect),(name,lba,before,after)
            exact(g.memory(p+B,4096),oldbuf)
            assert stats(g)==oldstats
        for lba in (0,15,22,31,38,4095,-1,4096):
            denied('blk_write',lba,-22)
        for lba in (4096,-1):
            denied('blk_read',lba,-22)
        denied('blk_init',0,-22)
        exact(g.disk.read_bytes(),EXPECTED)
        print('PASS actual native ATA pre-I/O allowlist: 11 invalid/reentry refusals, command/poll/data buffer/disk/QMP counts unchanged')
        # Read arbitrary legal LBAs outside the write ranges, including both
        # volume bounds and the gap between the two admitted slot ranges.
        for lba in (0,15,22,31,38,4095):
            call('blk_read',lba,0)
            exact(g.memory(p+B,512),f.sector(EXPECTED,lba))
        for i,lba in enumerate((*range(16,22),*range(32,38))):
            call('blk_read',lba,0)
            exact(g.memory(p+B,512),f.sector(EXPECTED,lba))
            # Write identical bytes into our disposable test volume; proves
            # all 12 admitted endpoints without altering FS contents.
            call('blk_write',lba,0)
            assert block(g,p)[15]==1
            if i==5:
                call('blk_flush',0,0)
                assert block(g,p)[15]==0
                assert stats(g)==(6*512,6,1,0)
        # Dirty close must flush the last six writes; no extra write command.
        call('blk_close',0,0)
        b=block(g,p);assert b[1]==3 and b[14:16]==(1,0)
        exact(g.memory(p+B,4096),bytes(4096))
        assert stats(g)==(12*512,12,2,0)
        for name,lba in (('blk_read',0),('blk_write',16),('blk_flush',0),('blk_close',0)):
            denied(name,lba,-19)
        exact(g.disk.read_bytes(),EXPECTED)
        exact((g.base/'esp.img').read_bytes(),v.c.IMG)
        exact(g.finished_disk(),EXPECTED)
        print(f'PASS {calls} actual native ATA calls: arbitrary reads, all 12 write LBAs, explicit flush, dirty auto-flush/close, four post-close refusals; exact disk unchanged, QMP 12 writes/2 flushes')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    v.initialize()
    replay()
    ata_policy()
    print('PASS independent R31-H fixture/repair and actual ATA allowlist/lifecycle replay')
