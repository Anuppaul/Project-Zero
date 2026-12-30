"""Independent PCI inventory oracle using actual QEMU device state.

No discovery generator import. query-pci gives topology/class/id/regions;
optional qtest independently reads every bus-0 function and recorded dword.
"""
import struct
BASE=0x192000
SIZE=0x3000
TABLE=0x100
STRIDE=44
CAP=256
MASK=(1<<64)-1
OFFSETS=(0,8,4,12,16,20,24,28,32,36)

def compatible(record):
    _,ident,cls,cmd,hdr,*_=record
    return (ident in (0x70108086,0x71118086) and cls>>16==0x0101
            and not cls&0x400 and cmd&1 and not hdr&0x007f0000)

def bdf(addr):
    assert addr&0xffff00ff==0x80000000
    return ((addr>>11)&31,(addr>>8)&7)

def query(g):
    # query-pci is an independent QEMU PCI topology API, not guest RAM.
    buses=g.qmp('query-pci')
    bus0=[x for x in buses if x['bus']==0]
    assert len(bus0)==1
    devices={}
    for x in bus0[0]['devices']:
        assert x['bus']==0
        key=(x['slot'],x['function'])
        assert key not in devices and 0<=key[0]<32 and 0<=key[1]<8
        devices[key]=x
    return devices

def regions(record,device):
    # Existing BAR addresses can be inferred from raw header dwords.
    # Do not write all-ones into live BARs to size them.
    bars=record[5:]
    hdr=(record[4]>>16)&0x7f
    maxbar=6 if hdr==0 else 2 if hdr==1 else 0
    for r in device.get('regions',[]):
        n=r['bar']
        if not 0<=n<maxbar:continue  # e.g. expansion ROM BAR not captured
        v=bars[n]
        if r['type']=='io':
            assert v&1,(record,r)
            address=v&~3
        else:
            assert r['type']=='memory' and not v&1,(record,r)
            address=v&~0xf
            if v&6==4:
                assert n+1<maxbar
                address|=bars[n+1]<<32
        # Unassigned region uses QEMU sentinel -1; otherwise exact.
        if r['address'] not in (-1,MASK):assert address==r['address'],(record,r,address)

def raw_config(g,records):
    q=g.qtest
    prior=q('inl 0xcf8')
    def read(addr):
        q(f'outl 0xcf8 {addr:#x}')
        return q('inl 0xcfc')
    actual={}
    timing={}
    try:
        for index in range(CAP):
            addr=0x80000000|(index<<8)
            ident=read(addr)
            if ident&0xffff==0xffff:continue
            vals=(addr,ident,*[read(addr|off) for off in OFFSETS[1:]])
            actual[addr]=vals
            if compatible(vals):timing[addr]=read(addr|0x40)
        assert actual=={r[0]:r for r in records},(actual,records)
    finally:
        # Restore even if oracle detects mismatch; never write config data.
        q(f'outl 0xcf8 {prior:#x}')
    assert q('inl 0xcf8')==prior
    return {addr:timing[addr] for addr in timing if timing[addr]&0x80000000}

def check(g,p,expected_status=0):
    data=g.memory(p+BASE,SIZE)
    magic,count,matches,accepted,status,scans,ident,cls,cmd,hdr,timing=struct.unpack_from('<8s10Q',data)
    if status>>63:status-=1<<64
    assert magic==b'PZDEV001' and status==expected_status
    assert 0<=count<=CAP and 0<=matches<=count and scans==CAP
    assert not any(data[88:TABLE])
    records=[struct.unpack_from('<11I',data,TABLE+i*STRIDE) for i in range(count)]
    assert not any(data[TABLE+count*STRIDE:])
    assert [r[0] for r in records]==sorted(set(r[0] for r in records))
    native={bdf(r[0]):r for r in records}
    devices=query(g)
    assert native.keys()==devices.keys(),(native.keys(),devices.keys())
    for key,r in native.items():
        x=devices[key]
        assert r[1]==(x['id']['device']<<16)|x['id']['vendor']
        assert r[1]&0xffff!=0xffff
        assert r[2]>>16==x['class_info']['class']
        regions(r,x)
    candidates=[r for r in records if compatible(r)]
    if hasattr(g,'qtest'):
        actual=raw_config(g,records)
        assert matches==len(actual),(matches,actual)
        if matches==1:assert actual=={accepted:timing}
        print('  PASS independent live qtest configuration reads: all 256 BDFs and all native raw dwords exact; CF8 latch restored')
    elif expected_status==0:
        assert len(candidates)>=1
    elif not candidates:assert matches==0
    else:
        raise AssertionError('compatible header candidates on refused VM require direct IDETIM verification')
    if expected_status==0:
        assert matches==1 and accepted in [r[0] for r in candidates]
        chosen=next(r for r in candidates if r[0]==accepted)
        assert tuple(chosen[1:5])==(ident,cls,cmd,hdr)
        assert 0<=timing<=0xffffffff and timing&0x80000000
        slot,fn=bdf(accepted)
        print(f'PASS PCI bus0 inventory {count}/256, QMP exact BDFs/IDs/classes/regions; unique legacy secondary IDE 00:{slot:02x}.{fn} ID={ident:08x}, command/status={cmd:08x}, class/rev={cls:08x}, IDETIM={timing:08x}')
    else:
        assert (matches==0 if expected_status==-19 else matches>1)
        assert (accepted,ident,cls,cmd,hdr,timing)==(0,0,0,0,0,0)
        print(f'PASS PCI clean refusal {status}: {count}/256 exact QMP inventory, {matches} compatible candidates; accepted metadata zero')
    return count,matches,accepted

def entry_probe(g,efi,expected_status=0,seed_latch=False,configure_ambiguity=False):
    """Fresh -S guest, hardware breaks before and after native discovery.

    Checks saved kernel register/flags, original CF8 latch, exact inventory
    and unchanged raw config snapshots without modifying executable bytes.
    Returns guest report pointer and host wall interval in milliseconds.
    """
    import time
    pe=struct.unpack_from('<I',efi,60)[0]
    opt=pe+24;base=struct.unpack_from('<Q',efi,opt+24)[0]
    name,vs,va,rs,off=struct.unpack_from('<8sIIII',efi,opt+240)
    assert name==b'.text\0\0\0'
    code=efi[off:off+min(vs,rs)]
    sig=bytes.fromhex('9cfa5355415441554156fc4d8da700201900')
    assert code.count(sig)==1
    idx=code.index(sig);entry=base+va+idx
    calls=[j for j in range(len(code)-10) if code[j]==0xe8
           and j+5+struct.unpack_from('<i',code,j+1)[0]==idx
           and code[j+5:j+10]==bytes.fromhex('4885c00f85')]
    assert len(calls)==1,calls
    done=base+va+calls[0]+5
    assert 'qXfer:features:read+' in g.remote('qSupported')
    assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
    assert g.remote('?').startswith('T05')
    assert g.remote(f'Z1,{entry:x},1')=='OK'
    assert g.remote('c').startswith('T05')
    assert g.remote(f'z1,{entry:x},1')=='OK'
    before=g.regs();p=before['R15']
    assert before['RIP']==entry and before['CR3']==p+0x123000
    assert g.memory(p+BASE,SIZE)==bytes(SIZE)
    q=g.qtest
    original_latch=q('inl 0xcf8')
    if configure_ambiguity:
        # External QEMU fixture setup only: firmware left the two
        # disk-less IDE controllers' secondary decode disabled. Enable
        # their I/O bit and IDETIM for an actual ambiguous topology.
        # Native discovery still performs no config-data writes; its
        # untouched-config evidence is captured AFTER this fixture setup.
        target=[(s,f) for (s,f),dev in query(g).items()
                if dev['id']['vendor']==0x8086 and dev['id']['device'] in (0x7010,0x7111)]
        assert len(target)==2
        for slot,fn in target:
            b=0x80000000|(slot<<11)|(fn<<8)
            q(f'outl 0xcf8 {b|4:#x}')
            command=q('inl 0xcfc')&0xffff
            q(f'outw 0xcfc {command|1:#x}')
            q(f'outl 0xcf8 {b|0x40:#x}')
            tim=q('inl 0xcfc')
            q(f'outl 0xcfc {tim|0x80000000:#x}')
            assert q('inl 0xcfc')&0x80000000
        q(f'outl 0xcf8 {original_latch:#x}')
        print('  test fixture: externally enabled secondary decode on two real QEMU IDE controllers before native discovery')
    if seed_latch:
        # Test-only address-latch seed, no config data write. A nonzero
        # sentinel distinguishes actual CF8 restoration from clearing.
        q('outl 0xcf8 0x80000008')
    latch=q('inl 0xcf8')
    assert not seed_latch or latch==0x80000008
    # Full header/config snapshots of all currently enumerated functions,
    # taken only while CPU is stopped. Includes command/status and IDETIM.
    def snapshot():
        out={}
        try:
            for s,f in query(g):
                b=0x80000000|(s<<11)|(f<<8)
                row=[]
                for off in range(0,0x100,4):
                    q(f'outl 0xcf8 {b|off:#x}')
                    row.append(q('inl 0xcfc'))
                out[b]=tuple(row)
        finally:q(f'outl 0xcf8 {latch:#x}')
        return out
    old=snapshot()
    assert q('inl 0xcf8')==latch
    assert g.remote(f'Z1,{done:x},1')=='OK'
    t=time.perf_counter_ns()
    assert g.remote('c').startswith('T05')
    ms=(time.perf_counter_ns()-t)/1e6
    assert g.remote(f'z1,{done:x},1')=='OK'
    after=g.regs()
    assert after['RIP']==done and after['RAX']==(expected_status&MASK),(after,expected_status)
    assert after['RSP']==before['RSP']+8
    assert all(after[k]==before[k] for k in ('RBX','RBP','R12','R13','R14','R15','CR0','CR3'))
    assert not (after['RFL']^before['RFL'])&~0x10100
    assert q('inl 0xcf8')==latch
    assert snapshot()==old
    assert q('inl 0xcf8')==latch
    check(g,p,expected_status)
    print(f'PASS native discovery entry/return ABI and {len(old)} full 256-byte PCI config snapshots unchanged; entry CF8 {latch:#x}; host wall {ms:.3f} ms incl debugger transport')
    if seed_latch:
        q(f'outl 0xcf8 {original_latch:#x}')
        assert q('inl 0xcf8')==original_latch
    return p,ms

def replay():
    """Run actual accepted, absent and ambiguous PCI discovery probes."""
    from pathlib import Path
    import contextlib,gzip,importlib.util,os,subprocess,hashlib
    from unittest.mock import patch
    import fixture
    here=Path(__file__).resolve().parent
    spec=importlib.util.spec_from_file_location('r31c_vm',here.parent/'os31c/vm_check.py')
    c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
    c.EFI=(here/'BOOTX64.EFI').read_bytes()
    c.IMG=gzip.decompress((here/'project-zero-r31g.img.gz').read_bytes())
    print('EFI SHA256',hashlib.sha256(c.EFI).hexdigest())
    class ProbeGuest(c.Guest):
        def __init__(self,mode):
            fds=[];real=subprocess.Popen
            def launch(args,**kw):
                args=args[:]
                if mode=='legacy':
                    args[args.index('q35,accel=tcg')]='pc,accel=tcg'
                    i=args.index('-drive',args.index('if=pflash,unit=1,format=raw,file=vars.fd')+1)
                    assert args[i+2]=='-device' and args[i+3].startswith('virtio-blk-pci')
                    args[i:i+4]=['-drive','format=raw,if=ide,index=0,snapshot=on,file=esp.img']
                    (kw['cwd']/'secondary.img').write_bytes(fixture.make())
                    args+=['-drive','format=raw,if=ide,index=2,snapshot=on,file=secondary.img']
                elif mode=='ambiguous':
                    args+=['-device','piix3-ide,id=ide_extra0,addr=0x2',
                           '-device','piix4-ide,id=ide_extra1,addr=0x3']
                fds.extend(c.channel(str(kw['cwd']/'qtest')))
                return real(args+['-qtest','pipe:qtest','-qtest-log','none'],**kw)
            try:
                with patch.object(subprocess,'Popen',launch):super().__init__(256,True)
            except BaseException:
                for fd in fds:os.close(fd)
                raise
            self.txq,self.rxq=fds;self.fds.extend(fds)
        def qtest(self,cmd):
            data=(cmd+'\n').encode()
            assert os.write(self.txq,data)==len(data)
            line=bytearray()
            while (ch:=c.readn(self.rxq,1))!=b'\n':line.extend(ch)
            parts=line.decode().split()
            assert parts[0]=='OK',(cmd,line)
            return int(parts[1],0) if len(parts)==2 else None
    for mode,expected in (('legacy',0),('absent',-19),('ambiguous',-17)):
        with contextlib.closing(ProbeGuest(mode)) as g:
            print(f'--- actual {mode} discovery topology ---')
            p,_=entry_probe(g,c.EFI,expected,seed_latch=True,configure_ambiguity=(mode=='ambiguous'))
            g.remote('c',run=True)
            marker=g.wait()
            if mode=='legacy':
                magic,p2,_,_=struct.unpack('<8sQQQ',marker)
                assert magic==b'PZLIVE02' and p2==p
                print('PASS accepted guest continued to resident ready')
            else:
                magic,status,phase,p2=struct.unpack('<8sQQQ',marker)
                assert magic==b'PZFAIL02' and status==0x8000000000000015 and p2==p
                g.qmp('stop')
                assert g.regs()['HLT']==1 and not g.regs()['RFL']&0x200
                assert g.memory(p+0x195000,0x7000)==bytes(0x7000)
                print(f'PASS {mode} q35 halted before ATA/console records initialized; clean PCI refusal retained')

if __name__=='__main__':replay()
