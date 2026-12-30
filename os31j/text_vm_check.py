"""Exact SDK bytes/mappings and actual CPL0 text draws; disposable isolated VM."""
import contextlib,hashlib,struct,time,statistics
import vm_check as v
from text_assets import *
from text_check import refs,oracle
from driver_check import breakpoint
from network_check import serial_probe

MASK=(1<<64)-1
SIZE=640*480*4

def run():
    import layout
    import fixture
    e,labels=layout.image();assert e==v.c.EFI
    data,bufs,desc,doc,ra=refs();disk=fixture.put_snapshot(fixture.make(),0,1)
    # Observe actual firmware placement without assuming preferred PE base.
    with contextlib.closing(v.Guest(256,False,initial=disk,vga='std')) as reference:
        magic,report,_,entry=struct.unpack('<8sQQQ',reference.wait())
        assert magic==b'PZLIVE02'
        base=entry-labels['entry']
        assert base%4096==0 and report==base+labels['report']
    pcs={k:base+x for k,x in labels.items()}
    print(f'Firmware-observed image base {base:#x}')
    with contextlib.closing(v.Guest(256,True,initial=disk,vga='std')) as g:
        assert 'qXfer:features:read+' in g.remote('qSupported')
        assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
        assert g.remote('?').startswith('T05')
        pc=pcs['poll'];breakpoint(g,pc);r=g.regs();p=r['R15'];rsp=r['RSP']
        assert r['CPL']==0 and r['CR3']==p+0x123000 and r['CR0']&12==0 and r['CR4']&0x600==0x600,r
        magic,ptr,_,entry=struct.unpack('<8sQQQ',g.wait());assert (magic,ptr,entry)==(b'PZLIVE02',p,pcs['entry'])
        mapping=v.walk_page_tables(g,p,r['CR3'],v.framebuffer(g,p))[0]
        for k,b in data.items():
            ptr=pcs[f'text_id{k}'];assert g.memory(ptr,len(b))==b
            assert hashlib.sha256(b).hexdigest()==PINS[k][2]
            for page in range(ptr&~4095,(ptr+len(b)+4095)&~4095,4096):
                assert mapping[page]==(page,False,k in (290,292)),(k,page,mapping[page])
        for off in (0x2dc000,0x35d000):assert p+off not in mapping
        for off in range(0x2dd000,STACK,4096):assert mapping[p+off]==(p+off,True,False)
        for off in range(CANVAS,0x372000,4096):assert mapping[p+off]==(p+off,True,False)
        print('PASS five exact pinned SDK component byte spans and native RX/RO-NX mappings; CR0/CR4 SSE, 128 dedicated stack RW-NX pages and two guard pages')
        marker=struct.unpack_from('<8s3Q',g.memory(p+TCTL,32));assert marker[0]==MAGIC and marker[1]==marker[2]>0 and marker[3]==0,marker
        print('Native initial GUI text count',marker[2])
        # Independently recompute the two unobscured initial text rectangles.
        g.qmp('screendump',filename='text-screen.ppm')
        head,rgb=(g.base/'text-screen.ppm').read_bytes().split(b'\n255\n',1)
        assert head.split()==[b'P6',b'640',b'480'] and len(rgb)==640*480*3
        framebuffer=g.memory(p+BACK,SIZE)
        for raw,x,y,w,h,fg,bg in ((b'Project Zero',32,4,240,48,0xf0f6fb,0x192f43),
                                    ('বাংলা'.encode(),52,222,200,48,0x58c7ad,0x203b50)):
            rc,_,pixels=oracle(data,bufs,desc,doc,ra,raw,w,h,fg,bg);assert rc==0
            for row in range(h):
                expected=pixels[row*w*4:(row+1)*w*4]
                actual=framebuffer[(y+row)*2560+x*4:(y+row)*2560+(x+w)*4]
                assert actual==expected,(raw,row,'backbuffer')
                wanted=bytearray(w*3);wanted[0::3]=expected[2::4];wanted[1::3]=expected[1::4];wanted[2::3]=expected[0::4]
                assert rgb[((y+row)*640+x)*3:((y+row)*640+x+w)*3]==wanted,(raw,row,'scanout')
            print('PASS initial visible English/Bengali scanout rectangle',raw.decode(),hashlib.sha256(pixels).hexdigest())

        # Source is read from actual immutable guest image; choose known English
        # and Bengali substrings without modifying even one guest instruction/data byte.
        source=g.memory(pcs['text_sources_start'],pcs['text_sources_end']-pcs['text_sources_start'])
        phrases=[b'Project Zero']
        candidates=['বাংলা','কর্ম','বাড়ি','প্রিয়','দৌড়']
        bengali=next((s.encode() for s in candidates if s.encode() in source),None)
        assert bengali is not None,('No supported Bengali source in static text span',source)
        phrases.append(bengali)
        reg_names={0:'RAX',1:'RBX',2:'RCX',3:'RDX',4:'RSI',5:'RDI',6:'RBP',7:'RSP',8:'R8',9:'R9',10:'R10',11:'R11',12:'R12',13:'R13',14:'R14',15:'R15'}
        initial=g.regs();timings=[];counts=[0,0]
        def reg(i,val):assert g.remote(f'P{i:x}='+(val&MASK).to_bytes(8,'little').hex())=='OK'
        def native(args,expected,observe=False):
            before=g.regs();assert before['RIP']==pc and before['RSP']==rsp
            for i,val in args.items():reg(i,val)
            slot=rsp-8;old=g.memory(slot,8);assert g.remote(f'M{slot:x},8:'+pc.to_bytes(8,'little').hex())=='OK'
            reg(7,slot);reg(16,pcs['text_draw'])
            t=time.perf_counter_ns()
            if observe:
                for name,stack_arg in (('text_id290','RDI'),('text_id292','RDI')):
                    breakpoint(g,pcs[name]);regs=g.regs()
                    assert regs['RSP']==p+STACK-8 and regs['RFL']&0x600==0,regs
                    if name=='text_id290':assert regs['RDI']==args[4] and regs['RSI']==args[2] and regs['RDX']==p+SCRATCH and regs['R8']==p+RECORDS
                    else:assert regs['RDI']==p+CANVAS and regs['RDX']==p+SCRATCH+0x40 and regs['R8']==p+RECORDS
            breakpoint(g,pc);timings.append((time.perf_counter_ns()-t)/1e6)
            after=g.regs();assert after['RSP']==rsp and after['RAX']==expected&MASK,(expected,args,after,struct.unpack_from('<8s14Q',g.memory(p+TCTL,120)))
            for i,k in reg_names.items():
                if i in (0,7):continue
                assert after[k]==(args.get(i,before[k])&MASK),(k,after[k],args.get(i,before[k]))
            assert (after['RFL']^before['RFL'])&0x600==0 and after['CR0']==before['CR0'] and after['CR3']==before['CR3'] and after['CR4']==before['CR4']
            assert g.remote(f'M{slot:x},8:'+old.hex())=='OK'
            for i,k in reg_names.items():
                if i!=7:reg(i,before[k])
            counts[expected!=0]+=1
        for i,raw in enumerate(phrases):
            x,y,w,h,fg,bg=9+i*330,7,300,64,0x1e2f3a,0xf1e0ca
            addr=pcs['text_sources_start']+source.index(raw)
            args={0:x,3:y,2:len(raw),4:addr,8:w,9:fg,10:bg,11:h}
            expect,rows,pixels=oracle(data,bufs,desc,doc,ra,raw,w,h,fg,bg);assert expect==0
            before=g.memory(p+BACK,SIZE);native(args,expect,observe=(i==0));after=g.memory(p+BACK,SIZE)
            want=bytearray(before)
            for row in range(h):want[(y+row)*2560+4*x:(y+row)*2560+4*(x+w)]=pixels[row*w*4:(row+1)*w*4]
            assert after==want and g.memory(p+CANVAS,len(pixels))==pixels
            records,advance=rows
            assert g.memory(p+RECORDS,len(records))==records
            ctl=struct.unpack_from('<8s14Q',g.memory(p+TCTL,120));assert ctl[4:8]==(len(raw),len(records)//24,advance,0)
            print('PASS exact actual SDK draw',raw.decode(),len(records)//24,'glyphs',hashlib.sha256(pixels).hexdigest())
            # Native SDK raster refusal, not merely wrapper preflight.
            invalid=args|{8:5};code,_,_=oracle(data,bufs,desc,doc,ra,raw,5,h,fg,bg);assert code==-28
            native(invalid,code);assert g.memory(p+BACK,SIZE)==after
            for invalid in (args|{0:640},args|{3:480},args|{2:257},args|{4:p+BACK},args|{9:0x1000000}):
                native(invalid,-22);assert g.memory(p+BACK,SIZE)==after
        m=struct.unpack_from('<8s3Q',g.memory(p+TCTL,32));assert m==(MAGIC,marker[1]+sum(counts),marker[2]+counts[0],marker[3]+counts[1]),m
        print('PASS actual VM',counts[0],'exact multilingual draws,',counts[1],'atomic refusals; all non-return GPRs/IF restored; text control counts exact')
        print('External GDB invocation median ms (includes debugger; not pure rendering time):',statistics.median(timings))
        assert g.disk.read_bytes()==disk
        g.remote('c',run=True);serial_probe(v,g,p)
        assert g.disk.read_bytes()==disk
        print('PASS continued actual resident UART; mounted disk unchanged')

if __name__=='__main__':v.initialize();run()
