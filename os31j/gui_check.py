"""Actual isolated QEMU VGA scanout, PS/2 input and physical memory checks."""
import contextlib, hashlib, struct, time, statistics, os, select
from pathlib import Path
import vm_check as v
import window_check as wc
P=4096;W=640;H=480;SIZE=W*H*4
DCTL=0x1a6000;WCTL=0x1a7000;WINDOWS=0x1a8000;BACK=0x1b0000;CON=0x199000
def word(g,p,offset):return struct.unpack('<Q',g.memory(p+offset,8))[0]
def rows(g,p):
    return struct.unpack('<8s13Q',g.memory(p+WCTL,112)),[struct.unpack('<8Q',g.memory(p+WINDOWS+i*64,64)) for i in range(2)]
def image(g,p,output=None):
    g.qmp('screendump',filename='screen.ppm')
    raw=(g.base/'screen.ppm').read_bytes()
    head,pixels=raw.split(b'\n255\n',1)
    assert head.split()==[b'P6',b'640',b'480'],head
    assert len(pixels)==W*H*3
    data=g.memory(p+BACK,SIZE)
    expected=bytearray(W*H*3)
    expected[0::3]=data[2::4];expected[1::3]=data[1::4];expected[2::3]=data[0::4]
    assert pixels==expected,('scanout mismatch',hashlib.sha256(pixels).hexdigest(),hashlib.sha256(expected).hexdigest())
    if output:
        from PIL import Image
        Image.frombytes('RGB',(W,H),pixels).save(output)
    return data
def key(g,name,down):
    g.qmp('input-send-event',events=[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':name}}}])
def console_byte(g,p,bounds,b):
    g.qmp('cont')
    assert os.write(g.tx, bytes([b]))==1
    a=v.c.readn(g.rx,32)
    assert a[:8]==b'PZACK002',a
    v.pause_poll(g,p,bounds)
def drain(g):
    out=bytearray()
    while select.select([g.rx],[],[],0)[0]:out.extend(os.read(g.rx,65536))
    assert out.endswith(v.READY),out[-100:]
def run(ram=256,vga='std',artifacts=False):
    with contextlib.closing(v.Guest(ram,vga=vga,nic='ne2k')) as g:
        p,base,sections,bounds,*_=v.ready(g)
        drain(g)
        print('display:',struct.unpack('<8s15Q',g.memory(p+DCTL,128)))
        if vga!='std':
            assert not any(g.memory(p+WCTL,P))
            assert not any(g.memory(p+BACK,SIZE))
            console_byte(g,p,bounds,42)
            print(f'PASS {ram}MiB {vga}: no graphics publication; resident COM1 and networking admission remain live')
            return
        control,window=rows(g,p)
        print('initial window records',control,window)
        first=image(g,p,Path(__file__).parent/'screen-initial.png' if artifacts else None)
        model=wc.Model();model.rendered();wc.compare(model,control,window,first)
        print('Initial scanout SHA256',hashlib.sha256(first).hexdigest())
        old=word(g,p,DCTL+72);timings=[]
        for name in ['tab','right','down','equal','minus','esc','2','tab','left','up','esc','esc','1']:
            seen=word(g,p,CON+168)
            g.qmp('cont');t=time.perf_counter_ns()
            key(g,name,True);time.sleep(.04);key(g,name,False)
            deadline=time.monotonic()+5
            while True:
                v.pause_poll(g,p,bounds)
                if word(g,p,CON+168)>=seen+2:break
                assert time.monotonic()<deadline
                g.qmp('cont');time.sleep(.01)
            n=word(g,p,DCTL+72)
            if n>old:timings.append((time.perf_counter_ns()-t)/1e6)
            control,window=rows(g,p)
            data=image(g,p)
            model.key(name);wc.compare(model,control,window,data)
            print('key',name,'present',n,control,window,hashlib.sha256(data).hexdigest()[:16])
            old=n
        image(g,p,Path(__file__).parent/'screen-final.png' if artifacts else None)
        print("PASS independent expected window records and exact composited pixels on all 14 actual frames")
        assert timings
        print('External input-to-confirmed-frame ms incl QMP and 40ms key dwell:',len(timings),statistics.median(timings),max(timings))
        console_byte(g,p,bounds,42)
if __name__=='__main__':
    v.initialize()
    run(256,artifacts=True)
    run(384)
    run(256,'absent')
