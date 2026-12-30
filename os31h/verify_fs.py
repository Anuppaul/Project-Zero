"""Actual QEMU replay; independent external fixture oracle."""
import contextlib,hashlib,struct,time,os,select
import vm_check as v
from fixture import make,encode_body,put_snapshot,parse_volume
F=0x19c000;ACTIVE=0x19d000;WORK=0x19e000;S=512
ROOT=(1,0,b'',b'')
BASE=[ROOT,(1,1,b'docs',b''),(1,1,b'tmp',b''),(2,2,b'alpha',bytes(range(192))),(2,2,b'draft',b'draft'),(1,2,b'sub',b''),(2,6,b'leaf',b'leaf'),(2,3,b'empty',b'')]
FINAL=BASE[:];FINAL[3]=(2,3,b'renamed',bytes(255-i for i in range(192)));FINAL[4]=(2,1,b'notes',b'Project Zero')
def body(gen):return encode_body(gen,{1:[ROOT],2:BASE,3:FINAL}[gen])
def expected(*gens):
    raw=make()
    for gen in gens:raw=put_snapshot(raw,(gen-1)&1,gen,body=body(gen))
    return raw
def exact(a,b,label):
    assert len(a)==len(b),(label,len(a),len(b))
    if a!=b:
        i=next(i for i,(x,y) in enumerate(zip(a,b)) if x!=y)
        raise AssertionError((label,i,a[i],b[i]))
def stat(g,p):
    data=g.memory(p+F,96);assert data[:8]==b'PZFS0001'
    return struct.unpack_from('<11Q',data,8)
def state(g,p,gen):
    st=stat(g,p)
    assert st[0]==1 and st[1]==gen and st[2]==(gen-1)&1 and not st[5],st
    exact(g.memory(p+ACTIVE,4096),body(gen)+bytes(1536),'active body')
    return st
def stats(g):
    rows={x.get('device'):x['stats'] for x in g.qmp('query-blockstats')}
    assert rows['ide0-hd0']['wr_bytes']==rows['ide0-hd0']['wr_operations']==0
    d=rows['ide1-hd0'];return tuple(d[k] for k in ('wr_bytes','wr_operations','flush_operations','failed_wr_operations'))
def ready_run(ram,initial,gen_before):
    with contextlib.closing(v.Guest(ram,False,initial=initial)) as g:
        marker=g.wait();elapsed=(time.perf_counter()-g.start)*1000
        assert marker[:8]==b'PZLIVE02',marker
        p,base,sections,bounds,b,raw=v.ready(g)
        v.discovery_check.check(g,p);st=state(g,p,3)
        disk=g.disk.read_bytes();exact(disk,expected(2,3),'whole committed disk')
        assert (g.base/'esp.img').read_bytes()==v.c.IMG
        n=3-gen_before
        assert stats(g)==(n*7*S,n*7,n*3,0),(stats(g),st)
        assert st[6]==n and st[7]==(gen_before<3) and st[8]==(2 if gen_before==0 else 1) and st[10]==(gen_before==0),st
        checks=struct.unpack('<Q',g.memory(p+F+0x800,8))[0];assert checks>=20
        preamble=bytearray()
        while select.select([g.rx],[],[],0)[0]:preamble.extend(os.read(g.rx,65536))
        assert preamble.endswith(v.READY),preamble
        g.qmp('cont');t=time.perf_counter_ns();os.write(g.tx,b'A');ack=v.c.readn(g.rx,32)
        assert struct.unpack('<8sQQQ',ack)==(b'PZACK002',65,1,8321),ack
        print(f'PASS integration {ram}MiB: {checks} native API receipts, gen3, exact 2MiB disk, QMP write bytes/ops/flush/fails={stats(g)}, boot {elapsed:.2f} ms, continued UART ACK {(time.perf_counter_ns()-t)/1e6:.3f} ms')
        return disk
def debugger(g):
    assert 'qXfer:features:read+' in g.remote('qSupported')
    assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
    assert g.remote('?').startswith('T05')
def stop(g,label):
    pc=PC[label]
    assert g.remote(f'Z1,{pc:x},1')=='OK'
    assert g.remote('c').startswith('T05')
    assert g.remote(f'z1,{pc:x},1')=='OK'
    r=g.regs();assert r['RIP']==pc and r['CPL']==0 and r['CR3']==r['R15']+0x123000
    return r['R15']
def kill(g):
    assert g.proc.poll() is None
    g.proc.kill();assert g.proc.wait(timeout=5)==-9
    raw=g.disk.read_bytes();g.release();return raw
def baseline():
    g=v.Guest(256,True)
    try:
        debugger(g);p=stop(g,'fs_base_ready');state(g,p,2)
        assert stats(g)==(14*S,14,6,0)
        raw=kill(g);g=None;exact(raw,expected(1,2),'native gen2 checkpoint')
        print('PASS native format + gen2 commit, SIGKILL after final flush; SHA256',hashlib.sha256(raw).hexdigest())
        return raw
    finally:
        if g is not None:g.close()
def recover(raw,allowed):
    with contextlib.closing(v.Guest(256,True,initial=raw)) as g:
        debugger(g);p=stop(g,'fs_mounted')
        gen=stat(g,p)[1];assert gen in allowed,(gen,allowed)
        st=state(g,p,gen);assert st[6:11]==(0,0,1,0,0),st
        assert stats(g)==(0,0,0,0);exact(g.disk.read_bytes(),raw,'read-only recovery')
        return gen,st[3:5]
def crash_cases(base):
    phases=[('fs_tx_invalidated',{2},1,1),('fs_tx_body_first',{2},2,1),('fs_tx_body_flushed',{2},6,2),('fs_tx_commit_written',{2,3},7,2),('fs_tx_committed',{3},7,3)]
    for label,allowed,writes,flushes in phases:
        g=v.Guest(256,True,initial=base)
        try:
            debugger(g);p=stop(g,label);st=stat(g,p);assert st[1]==2 and st[5]==1,st
            exact(g.memory(p+WORK,2560),body(3),'in-flight work')
            assert stats(g)==(writes*S,writes,flushes,0),(label,stats(g))
            t=time.perf_counter_ns();raw=kill(g);g=None
        finally:
            if g is not None:g.close()
        exact(raw[:16*S],base[:16*S],label+' before slot')
        exact(raw[22*S:],base[22*S:],label+' after slot')
        gen,masks=recover(raw,allowed)
        if gen==3:exact(raw,expected(2,3),'recovered new state')
        print(f'PASS SIGKILL {label}: writes={writes}, flushes={flushes}, recovered gen={gen}, masks={masks}, kill/reboot/check {(time.perf_counter_ns()-t)/1e6:.1f} ms, SHA256={hashlib.sha256(raw).hexdigest()}')
def refusals(base):
    for name,change in [('reserved_header',lambda b:b.__setitem__(32,1)),('bad_parent',lambda b:struct.pack_into('<Q',b,512+3*256+8,4)),('duplicate',lambda b:(struct.pack_into('<Q',b,512+4*256+16,4),b.__setitem__(slice(512+4*256+32,512+4*256+64),b'docs'+bytes(28)))),('padding',lambda b:b.__setitem__(512+4*256+255,1)),('count',lambda b:struct.pack_into('<Q',b,16,2))]:
        payload=bytearray(body(3));change(payload);raw=put_snapshot(base,0,3,body=payload)
        gen,masks=recover(raw,{2});assert masks==(2,1),(name,masks)
        print('PASS resealed malformed snapshot rejected, prior recovered:',name)
    dirty=bytearray(make());dirty[17*S]=1
    for name,raw in [('dirty-no-valid',bytes(dirty)),('both-commit-corrupt',base[:16*S]+bytes(S)+base[17*S:32*S]+bytes(S)+base[33*S:])]:
        with contextlib.closing(v.Guest(256,False,initial=raw)) as g:
            m=g.wait();assert m[:8]==b'PZFAIL02',(name,m)
            g.qmp('stop');p=g.regs()['R15'];st=stat(g,p)
            assert st[0]==2 and st[1]==0 and st[4] and st[6]==0,st
            assert stats(g)==(0,0,0,0);exact(g.disk.read_bytes(),raw,name)
            print('PASS fail-closed no automatic reformat:',name,st)
if __name__=='__main__':
    import layout
    v.initialize()
    e,labels=layout.image();exact(e,v.c.EFI,'breakpoint image provenance')
    base_addr=struct.unpack_from('<Q',e,struct.unpack_from('<I',e,60)[0]+48)[0]
    PC={name:base_addr+rva for name,rva in labels.items()}
    normal=ready_run(256,None,0)
    ready_run(384,normal,3)
    base=baseline();crash_cases(base);refusals(base)
    print('PASS R31-H actual VM filesystem integration, crash replay and fail-closed matrix')
