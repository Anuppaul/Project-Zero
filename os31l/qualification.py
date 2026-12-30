"""Actual native release lifecycle, independent byte oracle and refusal replay."""
import gzip,contextlib,time
import vm_release as v
import release_oracle as o
P=(v.K,v.L)
def image(name):return gzip.decompress((v.HERE/(name+'.img.gz')).read_bytes())
def command(target,mode,success=True,**kw):
    name=('deployment','install','update','rollback')[mode]
    start=time.perf_counter()
    with contextlib.closing(v.Guest(target,command=image(name),**kw)) as g:
        until=(b'PZREL:VERSION:1\r\n',b'PZREL:VERSION:2\r\n',b'PZREL:FAIL\r\n')
        serial=g.until(*until)
        assert (b'PZREL:SUCCESS\r\n' in serial)==success,serial[-300:]
        assert (b'PZREL:FAIL\r\n' in serial)!=success,serial[-300:]
        result=g.shutdown()
        if kw.get('second_target') is not None:assert (g.base/'other.img').read_bytes()==kw['second_target']
    if success:
        o.assert_transition(target,result,P,mode)
        state=o.inspect(result,P).selected
        assert f'PZREL:VERSION:{state.active}\r\n'.encode() in serial
        print(f'PASS native {name}: {state}, full-disk oracle {v.digest(result)}, {time.perf_counter()-start:.3f}s')
    else:
        o.assert_equal_image(target,result,'operation refusal')
        print(f'PASS native {name} refusal: complete target unchanged, {time.perf_counter()-start:.3f}s')
    return result
def refuse_boot(target):
    with contextlib.closing(v.Guest(target)) as g:
        out=g.until(b'PZREL:FAIL\r\n',b'PZREL:VERSION:1\r\n',b'PZREL:VERSION:2\r\n')
        assert b'PZREL:FAIL\r\n' in out,out[-100:]
        assert not g.log.read_bytes()
        after=g.shutdown()
        o.assert_equal_image(target,after,'boot refusal')
    print('PASS boot refused without execution or target writes')
def flip(blob,off):
    b=bytearray(blob);b[off]^=1;return bytes(b)
def run():
    blank=image('deployment')
    refuse_boot(blank)
    command(blank,2,False);command(blank,3,False)
    a=command(blank,1);v.boot(a,1)
    command(a,1,False);command(a,3,False)
    b=command(a,2);v.boot(b,2,ram=384)
    command(b,2,False)
    c=command(b,3);v.boot(c,1)
    d=command(c,2);v.boot(d,2)
    for name,offset in [('new metadata checksum',100002*512+64),('new payload body',104112*512+777),('new payload padding',104112*512+0x1fffff)]:
        damaged=flip(b,offset)
        assert o.inspect(damaged,P).selected.active==1
        v.boot(damaged,1,full=False)
        if 'payload' in name:command(damaged,2,False);command(damaged,3,False)
        print('PASS actual fallback:',name)
    refuse_boot(flip(a,100001*512+64))
    refuse_boot(flip(flip(b,100016*512+522),104112*512+522))
    command(flip(blank,100001*512+71),1,False)
    command(flip(blank,100000*512+8),1,False)
    command(blank,1,False,second_target=blank)
    command(blank,1,False,read_only=True)
    print('PASS normal install/update/rollback, corrupt metadata/payload, duplicate/wrong/readonly identity and preflight refusal')
    return a,b,c
if __name__=='__main__':run()
