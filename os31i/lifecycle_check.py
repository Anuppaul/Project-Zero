"""Actual disposable QEMU NIC entry/return checks and mount preservation.

Hardware breakpoints and external test stack setup only, no code changes,
no host NIC, no host IP socket or real network. All runtime I/O is native.
"""
import contextlib,os,select,struct,time
import vm_check as v
import fixture
from network_check import Link,driver,service,udp_request,parse_udp,serial_probe
MASK=(1<<64)-1
DCTL,RX,TX,SCTL,AUDIT=(0x1a1000,0x1a2000,0x1a3000,0x1a4000,0x1a5000)
def breakpoint(g,pc):
    assert g.remote(f'Z1,{pc:x},1')=='OK'
    assert g.remote('c').startswith('T05')
    assert g.remote(f'z1,{pc:x},1')=='OK'
    assert g.regs()['RIP']==pc

def disk_stats(g):
    rows={x.get('device'):x['stats'] for x in g.qmp('query-blockstats')}
    assert rows['ide0-hd0']['wr_bytes']==rows['ide0-hd0']['wr_operations']==0
    d=rows['ide1-hd0'];return tuple(d[k] for k in ('wr_bytes','wr_operations','flush_operations','failed_wr_operations'))

def ready_check(g,expected_state,gen,disk):
    p,base,sections,bounds,b,raw=v.ready(g)
    v.discovery_check.check(g,p)
    rows,_,_=v.c.walk_page_tables(g,p,p+v.c.PML4)
    for off in (DCTL,RX,TX,SCTL,AUDIT):assert rows[p+off]==(p+off,True,False)
    assert driver(g,p)['state']==expected_state
    assert g.memory(p+0x19c000,8)==b'PZFS0001'
    assert struct.unpack('<Q',g.memory(p+0x19c010,8))[0]==gen
    assert g.disk.read_bytes()==disk and (g.base/'esp.img').read_bytes()==v.c.IMG
    return p,bounds

def lifecycle(inject_fault=False):
    import layout
    e,labels=layout.image();assert e==v.c.EFI
    base=struct.unpack_from('<Q',e,struct.unpack_from('<I',e,60)[0]+48)[0]
    pcs={k:base+x for k,x in labels.items()}
    root=fixture.put_snapshot(fixture.make(),0,1)
    with contextlib.closing(v.Guest(256,True,initial=root)) as g:
        assert 'qXfer:features:read+' in g.remote('qSupported')
        assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
        assert g.remote('?').startswith('T05')
        pc=pcs['net_initialized'];breakpoint(g,pc)
        regs=g.regs();p=regs['R15'];rsp=regs['RSP']
        assert regs['CPL']==0 and regs['CR3']==p+0x123000 and regs['RAX']==0
        assert driver(g,p)['state']==1
        l=Link(g.net);assert not l.drain()
        def reg(i,value):assert g.remote(f'P{i:x}='+(value&MASK).to_bytes(8,'little').hex())=='OK'
        calls=0
        def native(name,arg,result):
            nonlocal calls
            before=g.regs();assert before['RIP']==pc and before['RSP']==rsp
            slot=rsp-8;old=g.memory(slot,8)
            assert g.remote(f'M{slot:x},8:'+pc.to_bytes(8,'little').hex())=='OK'
            reg(7,slot);reg(0,arg);reg(16,pcs[name]);breakpoint(g,pc)
            after=g.regs();assert after['RSP']==rsp and after['RAX']==result&MASK,(name,arg,after)
            assert all(after[k]==before[k] for k in ('RBX','RBP','R12','R13','R14','R15','CR0','CR3'))
            assert not (after['RFL']^before['RFL'])&0x600
            assert g.remote(f'M{slot:x},8:'+old.hex())=='OK'
            calls+=1
        before=driver(g,p)
        if inject_fault:
            # Test-only invalid boundary on the owned, emulated device.
            bar=before['bar']
            g.qtest(f'outb {bar:#x} 0x22')
            g.qtest(f'outb {bar+3:#x} 0x45')
            assert g.qtest(f'inb {bar+3:#x}')==0x45
            native('net_rx',0,-5)
            damaged=driver(g,p)
            assert damaged['state']==2 and damaged['rx_errors']==before['rx_errors']+1
            assert g.memory(p+RX,4096)==bytes(4096)
            for name in ('net_rx','net_tx','net_close'):native(name,60,-19)
            assert not l.drain()
            g.remote('c',run=True);assert g.wait()[:8]==b'PZLIVE02'
            p,bounds=ready_check(g,2,1,root);assert disk_stats(g)==(0,0,0,0)
            assert all(service(g,p)[k]==0 for k in ('frames','sent','errors','empty'))
            g.qmp('cont');serial_probe(v,g,p)
            print('PASS actual emulated NIC invalid ring boundary: native fail-closed state, zero RX, post-fault refuses; filesystem/UART continue')
            return
        for length in (0,59,1515,4096,-1):native('net_tx',length,-22)
        native('net_init',0,-22)
        after=driver(g,p);assert after['denied']==before['denied']+6
        assert all(after[k]==before[k] for k in ('state','bar','tx','tx_bytes','polls','dma_reads','dma_writes'))
        native('net_rx',0,-11);assert g.memory(p+RX,4096)==bytes(4096)
        native('net_close',0,0);assert driver(g,p)['state']==3 and driver(g,p)['closes']==1
        assert g.memory(p+RX,8192)==bytes(8192)
        for name in ('net_rx','net_tx','net_close'):native(name,60,-19)
        assert not l.drain()
        # Boot continues with network detached; mount and console remain live.
        g.remote('c',run=True);assert g.wait()[:8]==b'PZLIVE02'
        p,bounds=ready_check(g,3,1,root);assert disk_stats(g)==(0,0,0,0)
        assert all(service(g,p)[k]==0 for k in ('frames','sent','errors','empty'))
        g.qmp('cont');serial_probe(v,g,p);l.silent(.05)
        print(f'PASS {calls} actual native NIC lifecycle/ABI calls, invalid/reentry without I/O, no stale RX, close and post-close denial; resident UART/filesystem continued; supervisor-only network pages')

def persistence():
    rows=[(1,0,b'',b''),(1,1,b'archive',b''),(2,2,'বাংলা'.encode(),b'\x00\xff'+bytes(range(32)))]
    body=fixture.encode_body(7,rows)
    disk=fixture.put_snapshot(fixture.make(),0,7,body=body)
    with contextlib.closing(v.Guest(384,False,initial=disk)) as g:
        assert g.wait()[:8]==b'PZLIVE02'
        p,bounds=ready_check(g,1,7,disk)
        assert g.memory(p+0x19d000,4096)==body+bytes(1536)
        assert disk_stats(g)==(0,0,0,0)
        l=Link(g.net);assert not l.drain()
        g.qmp('cont');payload=b'record-native network / filesystem'
        t=time.perf_counter_ns();l.send(udp_request(payload,source=41109));parse_udp(l.receive(),payload,41109)
        elapsed=(time.perf_counter_ns()-t)/1e6
        serial_probe(v,g,p);v.pause_poll(g,p,bounds)
        assert g.disk.read_bytes()==disk and disk_stats(g)==(0,0,0,0)
        assert g.memory(p+0x19d000,4096)==body+bytes(1536)
        assert service(g,p)['sent']==1 and driver(g,p)['tx']==1
        print(f'PASS 384MiB generation7 filesystem with Bengali name and binary payload, exact disk unchanged during UDP/COM1 service, isolated VM UDP RTT {elapsed:.3f} ms')

def inherited_lab():
    # Test the optional native filesystem conformance boot with the NIC
    # present. Generated image is only temporary external layout output.
    import layout
    from verify_fs import expected
    prev_efi,prev_img=v.c.EFI,v.c.IMG
    e,_=layout.image(workload=True)
    v.c.EFI,v.c.IMG=e,layout.disk(e)
    try:
        with contextlib.closing(v.Guest(256,False)) as g:
            assert g.wait()[:8]==b'PZLIVE02'
            p,bounds=ready_check(g,1,3,expected(2,3))
            assert disk_stats(g)==(10752,21,9,0)
            assert struct.unpack('<Q',g.memory(p+0x19c800,8))[0]==77
            l=Link(g.net);assert not l.drain()
            g.qmp('cont')
            payload=b'PZFS native regression'
            l.send(udp_request(payload));parse_udp(l.receive(),payload,41000)
            serial_probe(v,g,p);v.pause_poll(g,p,bounds)
            assert g.disk.read_bytes()==expected(2,3) and disk_stats(g)==(10752,21,9,0)
            print('PASS actual R31-I lab profile: 77 prior native PZFS API receipts, exact gen2/gen3 disk, 21 writes/9 flushes, subsequent UDP and UART')
    finally:v.c.EFI,v.c.IMG=prev_efi,prev_img
if __name__=='__main__':
    v.initialize();lifecycle();lifecycle(True);persistence();inherited_lab()
    print('PASS actual R31-I lifecycle, isolation and persistent service integration')
