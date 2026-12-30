"""Native application execution and independent actual scanout oracle."""
from pathlib import Path
import contextlib,hashlib,struct,os,select,time
import vm_check as v
import fixture,window_check as wc,app_schedule_check as sc,apps
LC=0x38a000;AC=0x373000;SR=0x38c000
def packages(mode='fault'):return [apps.package(i,mode) for i in range(3)]
def volume(records):
    return fixture.put_snapshot(fixture.make(),0,9,[(fixture.DIR,0,b'',b'')]+records)
def files(pkgs,ids=(0,1,2)):
    return [(fixture.FILE,1,f'app{i}.pza'.encode(),pkgs[i]) for i in ids]
def q(g,addr):return struct.unpack('<Q',g.memory(addr,8))[0]
def loader(g,p,mask,status):
    h=struct.unpack('<8s7Q',g.memory(p+LC,64))
    assert h==(b'PZLOAD01',mask,mask.bit_count(),status.count(2),status.count(3),mask.bit_count(),mask,status.count(4)),h
    slots=[struct.unpack('<4Q',g.memory(p+LC+64+i*32,32)) for i in range(3)]
    assert [s[0] for s in slots]==status,(slots,status)
    assert g.memory(p+0x375000,3*0x7000)==bytes(3*0x7000)
def service(g,p,mask,mode):
    zero=(0,)*8
    expected=[(4,1,0,1,0,2,0,10),(4,0,1,1,0,2,0,8589934593),(3,0,0,0,3,0,-13,0) if mode=='fault' else zero]
    expected=[x if mask>>i&1 else zero for i,x in enumerate(expected)]
    raw=g.memory(p+SR,4096)
    assert raw[:8]==b'PZASVC01' and struct.unpack_from('<Q',raw,8)[0]==sum(x[0] for x in expected)
    actual=[struct.unpack_from('<6QqQ',raw,0x100+i*64) for i in range(3)]
    assert actual==expected,(actual,expected)
    print('  PASS exact per-app SDK authority and result receipts',actual)
def read_serial(g):
    out=bytearray()
    while select.select([g.rx],[],[],0)[0]:out.extend(os.read(g.rx,65536))
    assert out.endswith(v.READY),out[-200:]
    return bytes(out)
def check_screen(g,p,mask,complete,write=False):
    if g.vga!='std':return
    model=wc.Model();model.rendered()
    wanted=bytearray(model.frame())
    if mask:
        label=f'Apps {complete}/{mask.bit_count()}'
        pixels=wc.text(label,166,0x58c7ad,0x192f43)
        for y in range(48):
            off=((4+y)*640+288)*4
            wanted[off:off+166*4]=pixels[y*166*4:(y+1)*166*4]
    actual=g.memory(p+0x1b0000,640*480*4)
    assert actual==wanted,('desktop summary mismatch',hashlib.sha256(actual).hexdigest(),hashlib.sha256(wanted).hexdigest())
    g.qmp('screendump',filename='app-screen.ppm')
    raw=(g.base/'app-screen.ppm').read_bytes();head,rgb=raw.split(b'\n255\n',1)
    assert head.split()==[b'P6',b'640',b'480']
    expect=bytearray(640*480*3);expect[0::3]=actual[2::4];expect[1::3]=actual[1::4];expect[2::3]=actual[0::4]
    assert rgb==expect
    if write:
        from PIL import Image
        Image.frombytes('RGB',(640,480),rgb).save(Path(__file__).parent/'apps-screen.png')
    print('  PASS actual VGA application summary and all 307200 pixels against independent desktop oracle')
def reference(disk,pkgs,mask,status,ram=256,vga='std',mode='fault',write=False):
    t=time.perf_counter_ns()
    with contextlib.closing(v.Guest(ram,False,initial=disk,vga=vga)) as g:
        p,base,sections,bounds,*_=v.ready(g)
        elapsed=(time.perf_counter_ns()-t)/1e6
        loader(g,p,mask,status)
        calls=sc.check(g,p,mask,pkgs,variant='default' if mode=='fault' else 'budget')
        service(g,p,mask,mode)
        complete=q(g,p+AC+0x30)
        assert complete==(mask&3).bit_count(),(mask,complete)
        serial=read_serial(g)
        assert (f'Apps {complete}/{mask.bit_count()}\r\n'.encode() in serial)==bool(mask)
        check_screen(g,p,mask,complete,write)
        assert g.disk.read_bytes()==disk,'application admission wrote storage'
        g.qmp('cont');assert os.write(g.tx,b'*')==1
        ack=struct.unpack('<8s3Q',v.c.readn(g.rx,32))
        assert ack==(b'PZACK002',42,1,5377),ack
        g.qmp('stop');assert g.disk.read_bytes()==disk
        print(f'PASS app profile ram={ram} vga={vga} mask={mask:#x}: complete={complete}, {len(calls)} service calls, no disk mutation, live resident UART; external boot+oracle {elapsed:.3f} ms')
        return base
def run():
    pkgs=packages()
    reference(volume(files(pkgs)),pkgs,7,[1,1,1],write=True)
    reference(volume(files(pkgs,(1,))),pkgs,2,[2,1,2],ram=384)
    altered=[bytearray(x) for x in pkgs];altered[0][32]^=1;altered[1][16]^=1
    rec=[(fixture.FILE,1,b'app0.pza',bytes(altered[0])),(fixture.FILE,1,b'app1.pza',bytes(altered[1])),(fixture.FILE,1,b'app2.pza',pkgs[2][:-1])]
    reference(volume(rec),pkgs,0,[3,3,3])
    reference(volume(files(pkgs,(0,))+[(fixture.DIR,1,b'app1.pza',b''),(fixture.FILE,1,b'other.pza',pkgs[2])]),pkgs,1,[1,3,2],vga='absent')
    reference(volume([]),pkgs,0,[2,2,2])
if __name__=='__main__':
    v.initialize();run()
