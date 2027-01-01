"""Run the linked pre-publication packer and pre-I/O reader on bounded host records."""
import ctypes as c
import mmap,struct
from components43u import build,inspect,j,text,HERE
import runs43u as runs

def run():
    img,labels,size=build()
    assert inspect(img,labels,size)[0]==(HERE/'volume.bin').read_bytes()
    state=c.create_string_buffer(j.ARENA)
    address=c.addressof(state)
    def put(at,*args):struct.pack_into('<%dI'%len(args),state,at,*args)
    def get(at):return struct.unpack_from('<I',state,at)[0]
    with mmap.mmap(-1,1<<20,flags=mmap.MAP_PRIVATE|mmap.MAP_ANONYMOUS,
                   prot=mmap.PROT_READ|mmap.PROT_WRITE) as page:
        base=c.addressof(c.c_char.from_buffer(page))
        end=labels['m_limit']
        page[4096:end]=text(img,4096,end-4096)
        def find(start,stop,pattern):
            lo,hi=labels['j_'+start],labels['j_'+stop]
            match=bytes.fromhex(pattern)
            assert page[lo:hi].count(match)==1
            return page.find(match,lo,hi)
        def entry(at,start,stop):
            # Each stop is strictly outside the range under test. Return
            # before publishing a directory or submitting a device request.
            head=bytes.fromhex('53 55 4157 4989ff 4889f5 4889d3 fc e8')
            stub=head+struct.pack('<i',start-at-len(head)-4)+bytes.fromhex('415f 5d 5b c3')
            page[at:at+len(stub)]=stub
            page[stop:stop+3]=bytes.fromhex('31c0c3')
            return c.CFUNCTYPE(c.c_int,c.c_void_p,c.c_void_p,c.c_void_p)(base+at)
        pack=entry(0,labels['j_packed'],labels['j_commit'])
        read=entry(64,find('stream','gather_runs','488dbd'+j.d(runs.SRCV)+'8b4304'),
                   find('read_next','wide_source','833b02'))
        start=labels['o_cap_row']-12
        assert page[start:start+12]==bytes.fromhex('ba10000000498d9f'+j.d(j.ENT))
        capacity=entry(128,start,labels['j_publish_size'])
        ceiling=(196613-33-112640-528)//8
        put(j.PAGES,ceiling)
        assert not c.CDLL(None).mprotect(c.c_void_p(base),c.c_size_t(len(page)),mmap.PROT_READ|mmap.PROT_EXEC)
        total=refused=0
        for slot in range(j.SLOTS):
            shift=j.delta(slot)
            row=slot+5
            pos=j.ENT+row*128
            args=(address,address+shift,address+pos)
            for count in (1,2,13,14,15,37,38,40,41,53,511,512):
                c.memset(address+j.M,0,j.SLOT)
                put(j.QUOTA,2048)
                put(pos,1,1,count*4096)
                put(shift+runs.WRITTEN,count)
                wanted=b''.join(struct.pack('<II',i*2+1,1) for i in range(count))
                c.memmove(address+shift+runs.VEC,wanted,len(wanted))
                spill=(count+11)//13 if count>37 else 0
                put(shift+runs.EXCOUNT,spill)
                for i in range(spill):
                    struct.pack_into('<Q',state,shift+runs.EXLIST+i*8,address+j.END-128*(i+1))
                assert pack(*args)==0
                assert get(pos+12)==count and get(pos+124)==int(count>1)
                if spill:
                    assert state[j.M+32:j.M+40]==b'PZFSN001'
                    assert not any(state[runs.MORE:j.ENT])
                    for i in range(spill):
                        start=j.END-128*(i+1)
                        group=wanted[8+i*104:8+(i+1)*104]
                        record=struct.pack('<III4xB7x104s',3,row+1,len(group)//8,64,group)
                        assert state[start:start+128]==record
                elif count>1:
                    assert state[j.M+32:j.M+40]==b'PZFSM001'
                    inline=b''.join(struct.pack('<III',row+1,2*i+1,1) for i in range(1,count))
                    assert state[runs.MORE:j.ENT]==inline.ljust(432,b'\0')
                c.memset(address+shift+runs.SRCV,0,4096)
                assert read(*args)==0 and get(shift+runs.LIMIT)==count
                assert state[shift+runs.SRCV:shift+runs.EXLIST]==wanted.ljust(4096,b'\0')
                # Check physical high water on the actual packer's output.
                assert capacity(*args)==0
                assert get(j.QUOTA)==max(16,1<<(2*count-1).bit_length())
                put(j.QUOTA,2048)
                total+=1
            # Change one property of a fully packed 512-run stream at a time.
            last=j.END-128*spill
            head=j.END-128
            for edits in (((head+8,0),),((head+8,14),),((head+4,row),),
                          ((last+28,0),),((last+24,2048),),((last+24,0xffffffff),),
                          ((pos+12,511),),((pos+12,513),),
                          ((pos+12,513),(last+8,5),(last+56,1025),(last+60,1))):
                old=[(off,get(off)) for off,val in edits]
                for off,val in edits:put(off,val)
                guard=state[shift+runs.EXLIST:shift+runs.EXLIST+320]
                assert read(*args)==-5 and state[shift+runs.EXLIST:shift+runs.EXLIST+320]==guard
                for off,val in old:put(off,val)
                refused+=1
        # A high sparse logical size must never inflate the reservation.
        c.memset(address+j.M,0,j.SLOT)
        put(pos,2,0,0xffffffff,1)
        put(pos+112,0xffffffff,0xffffffff,1)
        for last_page in range(ceiling):
            put(pos+4,last_page)
            assert capacity(*args)==0
            assert get(j.QUOTA)==min(ceiling,max(16,1<<last_page.bit_length()))
        for first in (ceiling,0xffffffff):
            put(pos+4,first)
            assert capacity(*args)==-5 and get(j.QUOTA)==ceiling
        print('PASS native quota scans',total,'packed layouts,',ceiling,'sparse positions, 2 refusals')
        print('PASS metadata round trips',total,'rejected',refused,'slots',j.SLOTS,'maximum runs',runs.MAXRUN)

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
