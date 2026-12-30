"""Actual native R31-J VGA driver replay, private disposable QEMU VMs only."""
import contextlib,struct,time,statistics
import vm_check as v
import fixture,display_check as oracle
MASK=(1<<64)-1


def breakpoint(g,pc):
    assert g.remote(f'Z1,{pc:x},1')=='OK'
    assert g.remote('c').startswith('T05')
    assert g.remote(f'z1,{pc:x},1')=='OK'
    assert g.regs()['RIP']==pc


def run(profile):
    import layout
    e,labels=layout.image();assert e==v.c.EFI
    disk=fixture.put_snapshot(fixture.make(),0,1)
    vga='std' if profile=='pat-refused' else profile
    # Firmware may relocate this larger image. Get the actual image base from
    # a matching independent normal boot, never assume the PE preferred base.
    with contextlib.closing(v.Guest(256,False,initial=disk,vga=vga)) as ref:
        magic,rp,_,entry=struct.unpack('<8sQQQ',ref.wait());assert magic==b'PZLIVE02'
        entry_rva,_,_,sections=v.pe();base=entry-entry_rva
        assert rp==base+sections['.data'][1] and ref.disk.read_bytes()==disk
        print(f'  {profile} firmware actual image base {base:#x}')
    pcs={k:base+x for k,x in labels.items()}
    with contextlib.closing(v.Guest(256,True,initial=disk,vga=vga)) as g:
        assert 'qXfer:features:read+' in g.remote('qSupported')
        assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
        assert g.remote('?').startswith('T05')
        def reg(i,val):assert g.remote(f'P{i:x}='+(val&MASK).to_bytes(8,'little').hex())=='OK'
        if vga=='std':
            # Read the actual virtual CPU's IA32_PAT result directly after
            # the driver's native RDMSR, before its comparison or map.
            _,_,_,sections=v.pe();_,va,_,raw,_=sections['.text']
            start=raw+labels['display_init']-va
            end=raw+labels['display_present']-va
            snippet=e[start:end];pattern=bytes.fromhex('b9770200000f32c1e818')
            assert snippet.count(pattern)==1
            point=pcs['display_init']+snippet.index(pattern)+7
            breakpoint(g,point);r=g.regs();assert r['RCX']==0x277
            pat=((r['RDX']&0xffffffff)<<32)|(r['RAX']&0xffffffff)
            assert pat>>24&255==0,hex(pat)
            print(f'  actual IA32_PAT={pat:#018x}, PTE PAT=0/PCD=PWT=1 selects UC entry3')
            if profile=='pat-refused':
                # Test-only virtual CPU mutation: change only the unused PAT
                # entry3 to architectural UC- via an existing native WRMSR.
                # No executable memory changes and no host MSR writes.
                text=e[raw:raw+sections['.text'][2]]
                seq=bytes.fromhex('b9800000c00f320d000800000f30')
                assert text.count(seq)==1
                wrmsr=base+va+text.index(seq)+12
                changed=pat|(7<<24)
                reg(0,changed&0xffffffff);reg(2,0x277);reg(3,changed>>32);reg(16,wrmsr)
                assert g.remote('s').startswith('T05') and g.regs()['RIP']==wrmsr+2
                reg(0,r['RAX']);reg(2,r['RCX']);reg(3,r['RDX']);reg(16,point-2)
                breakpoint(g,point);now=g.regs()
                assert ((now['RDX']&0xffffffff)<<32)|(now['RAX']&0xffffffff)==changed
                print(f'  test-only CPU IA32_PAT entry3={changed>>24&255}, native admission must refuse')
        pc=pcs['gui_init'];breakpoint(g,pc)
        regs=g.regs();p=regs['R15'];rsp=regs['RSP']
        assert regs['CPL']==0 and regs['CR3']==p+0x123000
        calls=0
        def native(name,result):
            nonlocal calls
            before=g.regs();assert before['RIP']==pc and before['RSP']==rsp
            slot=rsp-8;old=g.memory(slot,8)
            assert g.remote(f'M{slot:x},8:'+pc.to_bytes(8,'little').hex())=='OK'
            reg(7,slot);reg(16,pcs[name]);t=time.perf_counter_ns();breakpoint(g,pc)
            dt=(time.perf_counter_ns()-t)/1e6
            after=g.regs();assert after['RSP']==rsp and after['RAX']==result&MASK,(name,after)
            assert all(after[k]==before[k] for k in ('RBX','RBP','R12','R13','R14','R15','CR0','CR3'))
            assert not (after['RFL']^before['RFL'])&0x600
            assert g.remote(f'M{slot:x},8:'+old.hex())=='OK';calls+=1
            return dt
        before=oracle.driver(g,p)
        assert before['presents']==before['copied']==0 and before['denied']==0
        if profile!='std':
            assert before['state']==0 and before['result']==(-17 if profile=='ambiguous' else -22 if profile=='pat-refused' else -19),(profile,before)
            tables=g.memory(p+0x123000,10*4096)
            assert g.memory(p+0x372000,4096)==bytes(4096)
            native('display_present',-19);native('display_init',-22)
            val=oracle.check(g,p,online=False);assert val['denied']==2
            assert g.memory(p+0x123000,10*4096)==tables
            assert g.memory(p+0x372000,4096)==bytes(4096)
            g.remote('c',run=True);assert g.wait()[:8]==b'PZLIVE02'
            assert g.disk.read_bytes()==disk
            print(f'PASS {profile}: exact native display denial/reentry, unchanged mappings and disk; resident ready; {calls} ABI calls')
            return
        assert before['state']==1
        # Use the actual GUI backbuffer (private kernel RAM) for a separate
        # test-only full-frame raster, then call the same native present.
        # Pattern varies across every pixel and page, including final pixel.
        data=bytearray(oracle.SIZE)
        for y in range(480):
            for x in range(640):
                off=4*(y*640+x)
                struct.pack_into('<I',data,off,((x*5+y*3)&255)|(((x+y*7)&255)<<8)|(((x*13+y)&255)<<16))
        times=[]
        for i in range(3):
            # Every present follows a distinct full-raster update.
            if i:
                for channel in range(3):
                    data[channel::4]=data[channel::4].translate(bytes((j+17+channel*19)&255 for j in range(256)))
            for off in range(0,len(data),1024):
                chunk=data[off:off+1024]
                assert g.remote(f'M{p+oracle.BACK+off:x},{len(chunk):x}:'+chunk.hex())=='OK'
            assert g.memory(p+oracle.BACK,len(data))==data
            times.append(native('display_present',0));row=oracle.check(g,p)
            assert row['presents']==i+1 and row['copied']==(i+1)*oracle.SIZE
        native('display_init',-22)
        after=oracle.driver(g,p);assert after['denied']==1 and after['result']==-22
        assert all(after[k]==row[k] for k in row if k not in ('denied','result'))
        assert g.disk.read_bytes()==disk
        print(f'PASS std VGA: three full {oracle.SIZE}-byte patterns copied, all actual 307200 RGB pixels exact, 4 ABI calls, repeated init refused without resetting device; median debugger-assisted present {statistics.median(times):.3f} ms; disk unchanged')

if __name__=='__main__':
    v.initialize()
    for profile in ('std','absent','unsupported','ambiguous','pat-refused'):run(profile)
