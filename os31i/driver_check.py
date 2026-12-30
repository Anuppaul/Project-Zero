"""QEMU-only NIC transfer conformance on the isolated AF_UNIX link.
Execute actual runtime entry points through hardware breakpoints; direct guest
buffer setup is test-only and never rewrites native instructions or disk data.
"""
import contextlib,struct,time,statistics
import vm_check as v
import fixture
from network_check import Link,driver,GUEST_MAC,PEER_MAC,RX,TX
from lifecycle_check import breakpoint,disk_stats
MASK=(1<<64)-1


def checked():
    import layout
    e,labels=layout.image();assert e==v.c.EFI
    base=struct.unpack_from('<Q',e,struct.unpack_from('<I',e,60)[0]+48)[0]
    pcs={k:base+x for k,x in labels.items()};disk=fixture.put_snapshot(fixture.make(),0,1)
    with contextlib.closing(v.Guest(256,True,initial=disk)) as g:
        assert 'qXfer:features:read+' in g.remote('qSupported')
        assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
        assert g.remote('?').startswith('T05')
        pc=pcs['net_initialized'];breakpoint(g,pc)
        regs=g.regs();p=regs['R15'];rsp=regs['RSP']
        assert regs['CPL']==0 and regs['CR3']==p+0x123000 and regs['RAX']==0
        link=Link(g.net);assert not link.drain()
        before=driver(g,p);assert before['state']==1 and before['dma_reads']==1
        calls=0
        def reg(i,value):assert g.remote(f'P{i:x}='+(value&MASK).to_bytes(8,'little').hex())=='OK'
        def native(name,arg=0):
            nonlocal calls
            b=g.regs();assert b['RIP']==pc and b['RSP']==rsp
            slot=rsp-8;old=g.memory(slot,8)
            assert g.remote(f'M{slot:x},8:'+pc.to_bytes(8,'little').hex())=='OK'
            reg(7,slot);reg(0,arg);reg(16,pcs[name]);breakpoint(g,pc)
            a=g.regs();assert a['RSP']==rsp
            assert all(a[k]==b[k] for k in ('RBX','RBP','R12','R13','R14','R15','CR0','CR3'))
            assert not (a['RFL']^b['RFL'])&0x600
            assert g.remote(f'M{slot:x},8:'+old.hex())=='OK'
            calls+=1
            return a['RAX'] if a['RAX']<1<<63 else a['RAX']-(1<<64)
        def store(address,data):
            # Chunked GDB writes are only to the supervisor transmit buffer.
            for i in range(0,len(data),256):
                chunk=data[i:i+256]
                assert g.remote(f'M{address+i:x},{len(chunk):x}:'+chunk.hex())=='OK'
        def frame(n,i,reverse=False):
            dst,src=(PEER_MAC,GUEST_MAC) if reverse else (GUEST_MAC,PEER_MAC)
            return dst+src+b'\x88\xb5'+bytes((j*29+i*17)&255 for j in range(n-14))
        # Independent ring cursor/physical wrap calculation. Include odd maximum,
        # full-size and page-edge cases to exercise exact rounded word transfers.
        ring_page=0x47;wraps=0;rxbytes=0;lengths=(60,61,248,249,504,505,1513,1514)*12
        timings=[]
        for i,n in enumerate(lengths):
            data=frame(n,i);t=time.perf_counter_ns();link.send(data)
            deadline=time.monotonic()+4
            while True:
                result=native('net_rx')
                if result!=-11:break
                assert time.monotonic()<deadline,('no RX',i)
            assert result==n,('RX',i,n,result,driver(g,p))
            timings.append((time.perf_counter_ns()-t)/1e6)
            assert g.memory(p+RX,4096)==data+bytes(4096-n)
            wraps+=ring_page*256+4+n>0x8000
            ring_page=0x46+((ring_page-0x46+(n+263)//256)%0x3a)
            rxbytes+=n
            row=driver(g,p)
            assert row['state']==1 and row['rx']==i+1 and row['rx_bytes']==rxbytes
            assert row['current']==ring_page and row['boundary']==(ring_page-1 if ring_page>0x46 else 0x7f)
            assert row['wrap']==wraps and row['dma_reads']==1+2*(i+1)+wraps
            assert row['last_rx_len']==n and row['rx_errors']==0
        assert wraps>0
        # Direct native TX: exact 60..1514 output lengths, including max odd.
        txlengths=(60,61,248,249,1513,1514);txbytes=0
        for i,n in enumerate(txlengths):
            data=frame(n,100+i,True)
            store(p+TX,data+b'\xff'+bytes(4096-n-1))
            assert native('net_tx',n)==0
            assert link.receive()==data
            assert g.memory(p+TX,4096)==data+bytes(4096-n)
            txbytes+=n
            row=driver(g,p)
            assert row['tx']==i+1 and row['tx_bytes']==txbytes and row['dma_writes']==i+1
            assert row['tx_errors']==0 and row['last_tx_len']==n and row['state']==1
        assert native('net_rx')==-11 and g.memory(p+RX,4096)==bytes(4096)
        assert native('net_close')==0 and g.memory(p+RX,8192)==bytes(8192)
        assert driver(g,p)['state']==3 and not link.drain()
        assert g.disk.read_bytes()==disk and disk_stats(g)==(0,0,0,0)
        print(f'PASS actual {len(lengths)} RX and {len(txlengths)} TX frames ({rxbytes}/{txbytes} bytes), {wraps} split-ring transfers; min 60/max 1514/odd max 1513; exact 4KiB buffers, cursor, DMA/byte/frame counters; {calls} ABI-preserving calls; disk unchanged')
        print(f'External debugger-assisted RX completion latency (includes breakpoint and register traffic): median {statistics.median(timings):.3f} ms, max {max(timings):.3f} ms')

if __name__=='__main__':
    v.initialize();checked()
