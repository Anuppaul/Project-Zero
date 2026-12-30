"""Actual mount-only service profile verification, separate from lab probe.

Uses existing VM/CPU oracles against the service image, independent media
encoder/parser, QMP backend disk statistics, and live UART challenge.
"""
import contextlib,gzip,hashlib,os,select,struct,time
from pathlib import Path
import vm_check as v
from fixture import make,encode_body,put_snapshot,parse_volume
from verify_fs import exact,stats

HERE=Path(__file__).resolve().parent
F=0x19c000;ACTIVE=0x19d000;WORK=0x19e000;SCAN=0x19f000;REQ=0x1a0000
P=4096;S=512


def initialize():
    # Reuse the inherited oracle globals, then explicitly select the service
    # media. Both artifact provenance and full immutable code are checked.
    v.initialize()
    v.c.EFI=(HERE/'BOOTX64-service.EFI').read_bytes()
    v.c.IMG=gzip.decompress((HERE/'project-zero-r31h-service.img.gz').read_bytes())
    from audit_media import parse
    assert parse(v.c.IMG)[0]==v.c.EFI
    import layout
    generated,_=layout.image(workload=False)
    exact(generated,v.c.EFI,'service image deterministic rebuild')
    exact(layout.disk(generated),v.c.IMG,'service GPT/FAT deterministic rebuild')
    print('SERVICE EFI SHA256',hashlib.sha256(v.c.EFI).hexdigest())
    print('SERVICE raw boot disk SHA256',hashlib.sha256(v.c.IMG).hexdigest())


def check(ram,initial,want_disk,want_body,gen,valid,formatted):
    with contextlib.closing(v.Guest(ram,False,initial=initial)) as g:
        marker=g.wait();elapsed=(time.perf_counter()-g.start)*1000
        assert marker[:8]==b'PZLIVE02',marker
        p,base,sections,bounds,b,raw=v.ready(g)
        v.discovery_check.check(g,p)
        # Exact control page: no scripted probe receipts or trailing data.
        ctl=bytearray(P)
        struct.pack_into('<8s11Q',ctl,0,b'PZFS0001',1,gen,(gen-1)&1,valid,0,0,
                         int(formatted),0,2 if formatted else 1,0,int(formatted))
        exact(g.memory(p+F,P),ctl,'mount-only FCTL and untouched probe counters')
        exact(g.memory(p+ACTIVE,P),want_body+bytes(P-len(want_body)),'selected canonical native body')
        exact(g.memory(p+WORK,3*P),bytes(3*P),'unused work/scan/request pages')
        leaves,_,_=v.c.walk_page_tables(g,p,p+v.c.PML4)
        for off in (F,ACTIVE,WORK,SCAN,REQ):assert leaves[p+off]==(p+off,True,False)
        exact(g.disk.read_bytes(),want_disk,'whole mounted data volume')
        parsed=parse_volume(want_disk)
        assert parsed['state']=='valid' and parsed['selected']['generation']==gen and parsed['reserved_clean']
        exact((g.base/'esp.img').read_bytes(),v.c.IMG,'immutable primary boot media')
        wanted_stats=(7*S,7,3,0) if formatted else (0,0,0,0)
        assert stats(g)==wanted_stats,(stats(g),wanted_stats)
        # Actual block driver remains attached, no fixture probe writes.
        magic,*values=struct.unpack('<8s10Qq4Q',g.memory(p+0x195000,128))
        state,capacity,sector,reads,writes,flushes,denied,commands,polls,status,result,mask,last,closed,dirty=values
        assert magic==b'PZATA001' and (state,capacity,sector,reads,writes,flushes,denied,commands,result,mask,last,closed,dirty)==(2,4096,512,13,7 if formatted else 0,3 if formatted else 0,0,24 if formatted else 14,0,3,16 if formatted else 37,0,0),values
        assert polls>0 and status&0xa9==0 and status&0x40
        preamble=bytearray()
        while select.select([g.rx],[],[],0)[0]:preamble.extend(os.read(g.rx,65536))
        assert preamble.endswith(v.READY),preamble
        g.qmp('cont');t=time.perf_counter_ns();assert os.write(g.tx,b'A')==1
        ack=v.c.readn(g.rx,32);latency=(time.perf_counter_ns()-t)/1e6
        assert struct.unpack('<8sQQQ',ack)==(b'PZACK002',65,1,8321),ack
        v.pause_poll(g,p,bounds)
        exact(g.memory(p+F,P),ctl,'control stable during resident UART')
        exact(g.disk.read_bytes(),want_disk,'volume unchanged during resident UART')
        assert stats(g)==wanted_stats
        print(f'PASS service mount-only {ram}MiB: gen {gen}, {parsed["selected"]["count"]} entries, full volume exact; QMP write bytes/ops/flush/fail {wanted_stats}; FCTL/ACTIVE/WORK/SCAN/REQ supervisor RW/NX, boot {elapsed:.1f} ms, actual UART ACK {latency:.3f} ms')


def run():
    initialize()
    blank=make();root=encode_body(1)
    check(256,blank,put_snapshot(blank,0,1,body=root),root,1,1,True)
    # A non-lab arbitrary namespace and generation well beyond 3, with an
    # older valid snapshot in the other slot. The service must only mount.
    older=encode_body(6,[(1,0,b'',b''),(2,1,b'old',b'prior')])
    arbitrary=encode_body(7,[(1,0,b'',b''),(1,1,b'archive',b''),
                             (2,2,'বাংলা'.encode(),b'opaque bytes\x00\xff'),
                             (2,1,b'outside-lab',bytes(range(24)))])
    disk=put_snapshot(put_snapshot(blank,1,6,body=older),0,7,body=arbitrary)
    check(384,disk,disk,arbitrary,7,3,False)
    print('PASS service profile actual fresh format and arbitrary recovered generation; no lab namespace execution')

if __name__=='__main__':run()
