"""Independent QEMU VGA hardware/memory conformance oracle.
Call with Guest paused in resident loop. No runtime modifications, no
compiler or assembler. Compare live VGA scanout, page tables, mode and RAM.
"""
import struct,hashlib
DCTL=0x1a6000;BACK=0x1b0000;SIZE=640*480*4;P=4096
ADDR=0x000ffffffffff000;NX=1<<63
NAMES=('state','bdf','lfb','width','height','bpp','stride','length','presents',
       'copied','result','id','enable','mapped','denied')

def driver(g,p):
    raw=g.memory(p+DCTL,P)
    assert raw[:8]==b'PZDIS001'
    val=dict(zip(NAMES,struct.unpack_from('<15Q',raw,8)))
    if val['result']>>63:val['result']-=1<<64
    assert raw[128:]==bytes(P-128)
    return val

def mode(g):
    # Read actual device registers via the VM test-only I/O channel; restore
    # index latch so verification does not change driver-visible state.
    saved=g.qtest('inw 0x1ce');out=[]
    try:
        for index in (0,1,2,3,4,6,8,9):
            g.qtest(f'outw 0x1ce {index}');out.append(g.qtest('inw 0x1cf'))
    finally:g.qtest(f'outw 0x1ce {saved}')
    return tuple(out)

def framebuffer(g,p):
    raw=g.memory(p+BACK,SIZE)
    # QMP scanout PPM has RGB triples; native BGRX RAM is independently
    # converted without consulting renderer or driver's emitted bytes.
    g.qmp('screendump',filename='display-oracle.ppm')
    ppm=(g.base/'display-oracle.ppm').read_bytes()
    header=b'P6\n640 480\n255\n';assert ppm.startswith(header)
    observed=ppm[len(header):];assert len(observed)==640*480*3
    expected=bytearray(len(observed));expected[0::3]=raw[2::4];expected[1::3]=raw[1::4];expected[2::3]=raw[0::4]
    assert observed==expected,('scanout differs from backbuffer',next(i for i,(a,b) in enumerate(zip(observed,expected)) if a!=b))
    return hashlib.sha256(raw).hexdigest(),hashlib.sha256(observed).hexdigest()

def check(g,p,online=True,scanout=True):
    val=driver(g,p)
    if not online:
        assert val['state'] in (0,2) and val['result']<0
        assert all(val[k]==0 for k in ('width','height','bpp','stride','length','presents','copied','mapped'))
        print('  VGA offline/refused:',val)
        return val
    assert val['state']==1 and val['result']==0 and val['denied']==0
    assert tuple(val[k] for k in ('width','height','bpp','stride','length','id','enable','mapped'))==(640,480,32,2560,SIZE,0xb0c5,0x41,300)
    assert val['presents']>=1 and val['copied']==val['presents']*SIZE
    base=val['lfb'];assert base%0x1000000==0 and 0x80000000<=base<=0xf0000000
    inv=g.memory(p+0x192000,0x3000);assert inv[:8]==b'PZDEV001'
    count=struct.unpack_from('<Q',inv,8)[0]
    rows=[struct.unpack_from('<11I',inv,0x100+44*i) for i in range(count)]
    matches=[r for r in rows if r[1]==0x11111234];assert len(matches)==1
    r=matches[0];assert r[0]==val['bdf'] and r[2]>>16==0x0300 and r[3]&3==3 and r[4]>>16&0x7f==0 and r[5]==base|8
    assert mode(g)==(0xb0c5,640,480,32,0x41,640,0,0)
    assert g.memory(p+0x23000+(base>>12),300)==bytes(300)
    # Actual PML4->PDPT->PD->PT; exact reserved table and all 512 entries.
    def table(addr):return struct.unpack('<512Q',g.memory(addr,P))
    root=table(p+0x123000);pdpt=table(root[0]&ADDR);pd=table(pdpt[base>>30]&ADDR)
    entry=pd[(base>>21)&511];pt=entry&ADDR
    assert entry&~ADDR in (3,0x23) and pt==p+0x372000
    values=table(pt)
    for i,e in enumerate(values):
        if i<300:assert e&~0x60==(NX|0x1b|(base+i*P)),(i,hex(e))
        else:assert e==0,(i,hex(e))
    if scanout:
        h1,h2=framebuffer(g,p)
        print('  VGA actual full scanout exact: BGRX',h1,'RGB',h2)
    print(f'  VGA actual 640x480x32, PCI {val["bdf"]:#x}, LFB {base:#x}, exact 300 UC/NX supervisor pages, {val["presents"]} presents / {val["copied"]} bytes')
    return val
