"""Host-native exact SDK and independent pixel oracle; external testing only."""
import ctypes as C, mmap, struct, hashlib, sys, statistics, time
from pathlib import Path
from text_assets import *
sys.path.insert(0,str(ROOT/'os31-boot'));from build import Bytes,align
P=C.c_void_p;Q=C.c_uint64
LIB=C.CDLL(None)
keep=[]
def map_bytes(b,prot=5):
    m=mmap.mmap(-1,len(b),prot=3);m.write(b);p=C.addressof(C.c_char.from_buffer(m));assert LIB.mprotect(P(p),Q(len(b)),prot)==0;keep.append(m);return p

def refs():
    data=assets();bufs={k:C.create_string_buffer(data[k]) for k in (177,133,291)}
    desc=(Q*4)(C.addressof(bufs[177]),len(data[177]),C.addressof(bufs[133]),len(data[133]))
    fun=C.CFUNCTYPE(C.c_int64,P,Q,P,Q,P,Q)
    doc,ra=(fun(map_bytes(data[k])) for k in (290,292))
    return data,bufs,desc,doc,ra

def oracle(data,bufs,desc,doc,ra,raw,w,h,fg,bg):
    n=doc(raw,len(raw),desc,32,None,0)
    if n<0:return n,None,None
    rows=C.create_string_buffer(n*24);assert doc(raw,len(raw),desc,32,rows if n else None,n)==n
    if any(r[0]==0xffffffff for r in struct.iter_unpack('<IiiiII',rows.raw)):return -95,None,None
    pixels=struct.pack('<I',bg)*(w*h);canvas=C.create_string_buffer(pixels,len(pixels))
    d=struct.pack('<6I3Q',w,h,4,40,fg,256,C.addressof(bufs[291]),len(data[291]),0)
    adv=ra(canvas,w*h,d,48,rows,n)
    if adv<0:return adv,None,None
    atlas=data[291];dst=[bg]*(w*h);pen=0
    def scale(a):return (abs(a)*32+500)//1000*(1 if a>=0 else -1)
    for gid,advance,dx,dy,lo,hi in struct.iter_unpack('<IiiiII',rows.raw):
        off,gw,gh,bx,by,size=struct.unpack_from('<IHHhhI',atlas,16+16*gid)
        xx=4+scale(pen+dx)+bx;yy=40-scale(dy)+by
        assert off and off+size<=len(atlas) and size==gw*gh and 0<=xx<=w-gw and 0<=yy<=h-gh
        for k,v in enumerate(atlas[off:off+size]):
            row,col=divmod(k,gw);at=(yy+row)*w+xx+col;alpha=v+(v>>7)
            dst[at]=sum((((dst[at]>>bit&255)*(256-alpha)+(fg>>bit&255)*alpha)>>8)<<bit for bit in (0,8,16,24))
        pen+=advance
    wanted=struct.pack('<%dI'%len(dst),*dst);assert pen==adv and canvas.raw==wanted
    return 0,(rows.raw,adv),wanted

CASES=['Project Zero','Desktop','System','Controls','x86-64','Record OS','Arrows move','+/- resize','1 System','2 Keys','Tab focus','Esc close','Local session','1/2 reopen','বাংলা','কর্ম','দৌড়','সূর্য','বাড়ি','প্রিয়','কর্ম AV','A বাংলা B','Café','', 'A\nB', '😀','A'*256]

def main():
    data,bufs,desc,doc,ra=refs()
    a=Bytes()
    a.l('init_thunk');a.h('4157 4989ff');a.r('e8','text_init_core');a.h('415f c3')
    a.l('draw_thunk');a.h('4157 4989ff 488b06 488b5608 488b4e10 4c8b4620 4c8b4e28 4c8b5630 4c8b5e38 488b7618');a.r('e8','text_draw_core');a.h('415f c3')
    emit(a);ro=align(0x1000+len(a.raw),4096);offsets=[]
    def strings(a,base):
        b=bytearray()
        for s in CASES:
            raw=s.encode();offsets.append(base+len(b));b.extend(raw)
        offsets.append(base+len(b));b.extend(b'\xff');return bytes(b)
    blob=rodata(a,b'',ro,strings);code=a.finish();img=map_bytes(bytes(4096)+code+bytes(ro-4096-len(code))+blob)
    # RO data is non-executable in the image just like the OS.
    assert LIB.mprotect(P(img+ro),Q(len(blob)),1)==0
    ram=mmap.mmap(-1,0x372000,prot=3);p=C.addressof(C.c_char.from_buffer(ram))
    for guard in (0x2dc000,0x35d000):assert LIB.mprotect(P(p+guard),Q(4096),0)==0
    init=C.CFUNCTYPE(C.c_int64,P)(img+a.labels['init_thunk']);draw=C.CFUNCTYPE(C.c_int64,P,P)(img+a.labels['draw_thunk'])
    assert init(p)==0 and init(p)==-22
    # Corresponding static window widths, and independent multilingual exercises.
    widths=[240,160,184,184,200,200,200,200,142,142,160,160,200,200]+[320]*14
    wins=losses=0;elapsed=[]
    for i,raw in enumerate([s.encode() for s in CASES]+[b'\xff']):
        w=widths[i];h=48;fg=0x1a2b3c;bg=0xe3dfd8;x=21;y=31
        expect,raster,pixels=oracle(data,bufs,desc,doc,ra,raw,w,h,fg,bg)
        ram[BACK:BACK+640*480*4]=b'Z'*(640*480*4)
        args=(Q*8)(x,y,len(raw),img+offsets[i],w,fg,bg,h)
        t=time.perf_counter_ns();got=draw(p,args);elapsed.append((time.perf_counter_ns()-t)/1e6)
        assert got==expect,(i,raw,got,expect)
        actual=ram[BACK:BACK+640*480*4]
        wanted=bytearray(b'Z'*len(actual))
        if expect==0:
            wins+=1
            rows,adv=raster
            assert ram[RECORDS:RECORDS+len(rows)]==rows
            assert struct.unpack_from('<Q',ram,TCTL+48)[0]==adv
            for r in range(h):wanted[(y+r)*2560+x*4:(y+r)*2560+(x+w)*4]=pixels[r*w*4:(r+1)*w*4]
            assert ram[CANVAS:CANVAS+w*h*4]==pixels
        else:losses+=1
        assert actual==wanted,(raw,expect)
        print('  text',raw.decode(errors='replace'),w,h,expect,'glyphs',len(raster[0])//24 if raster else '-')
    print('PASS exact native text wrapper',wins,'successful and',losses,'refused source cases; all full backbuffers and raster pixels compared')
    before=ram[BACK:BACK+640*480*4]
    good=[21,31,1,img+offsets[0],200,0x123456,0xabcdef,48]
    for field,value in ((0,640),(1,480),(2,257),(3,p),(3,img+a.labels['text_sources_end']),(4,4),(4,321),(5,0x1000000),(6,0xffffffff),(7,47),(7,65),(0,441),(1,433)):
        x=good[:];x[field]=value;assert draw(p,(Q*8)(*x))==-22,(field,value);assert ram[BACK:BACK+640*480*4]==before
    ctl=struct.unpack_from('<8s14Q',ram,TCTL);assert ctl[0]==MAGIC and ctl[1:4]==(wins+losses+13,wins,losses+13),ctl
    print('PASS 13 invalid bounds/color/source cases; no partial backbuffer publication')
    print('Host native wrapper median %.3f ms; %d timed cases'%(statistics.median(elapsed),len(elapsed)))

if __name__=='__main__':main()
