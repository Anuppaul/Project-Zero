"""Host-only differential exercise of the native allocator in each worker context."""
import ctypes as c,random,mmap,struct
from components43u import build,inspect,text,j
import runs43u as runs

def oracle(taken,n,cap,budget):
    free=[]
    for i in range(cap):
        if i in taken:continue
        if free and sum(free[-1])==i:free[-1][1]+=1
        else:free.append([i,1])
    for pos,length in free:
        if length>=n:return [(pos,n)]
    plan=[]
    for pos,length in free:
        if len(plan)>budget:return None
        amount=min(length,n)
        plan.append((pos,amount))
        n-=amount
        if not n:return plan
    return None

def run():
    img,l,size=build()
    inspect(img,l,size)
    state=c.create_string_buffer(j.ARENA)
    def put(at,*args):struct.pack_into('<%dI'%len(args),state,at,*args)
    def get(at):return struct.unpack_from('<I',state,at)[0]
    mem=mmap.mmap(-1,1<<20,flags=mmap.MAP_PRIVATE|mmap.MAP_ANONYMOUS,prot=mmap.PROT_READ|mmap.PROT_WRITE)
    base=c.addressof(c.c_char.from_buffer(mem))
    mem[4096:l['m_limit']]=text(img,4096,l['m_limit']-4096)
    functions=[]
    for lane in range(j.SLOTS):
        prefix='j_'
        offset=lane*32
        stub=bytes.fromhex('53 55 4157 4989ff 488daf'+j.d(j.delta(lane))+' e8')
        suffix=bytes.fromhex('415f 5d 5b c3')
        disp=l[prefix+'search_space']-(offset+len(stub)+4)
        code=stub+struct.pack('<i',disp)+suffix
        assert len(code)<=32 and offset+32<=4096
        mem[offset:offset+len(code)]=code
        # Return the chosen ranges to the harness at the pre-I/O boundary.
        stop=l[prefix+'planned']
        if not lane:assert mem[stop:stop+11]==bytes.fromhex('41c787'+j.d(j.PLAN)+j.d(0))
        mem[stop:stop+3]=bytes.fromhex('31c0c3')
        functions.append(c.CFUNCTYPE(c.c_int,c.c_void_p)(base+offset))
    assert not c.CDLL(None).mprotect(c.c_void_p(base),c.c_size_t(len(mem)),mmap.PROT_READ|mmap.PROT_EXEC)
    rng=random.Random(430013)
    totals=[0]*3
    for lane,fn in enumerate(functions):
        shift=j.delta(lane)
        for trial in range(262):
            cap=1030 if trial in (4,5) else 96 if trial<4 else rng.randint(16,140)
            used=set(range(1,cap,2)) if trial<6 else {k for k in range(cap) if rng.randrange(3)==0}
            ordered=sorted(used)
            rng.shuffle(ordered)
            extra=0 if trial<6 else min(len(used)//4,rng.randrange(6))
            peer=0 if trial<6 else min(len(used)//4,rng.randrange(6))
            c.memset(c.addressof(state)+j.M,0,j.SLOT)
            for idx in range(j.SLOTS):put(j.JOB+j.delta(idx)+160,0);put(runs.EXCOUNT+j.delta(idx),0)
            put(j.QUOTA,cap)
            for i,at in enumerate(ordered[extra+peer:]):put(j.ENT+i*128,1,at,0,1)
            for i,at in enumerate(ordered[:extra]):put(runs.MORE+i*12,1,at,1)
            other=j.delta((lane+1)%j.SLOTS)
            if peer:
                put(j.JOB+other+160,1);put(runs.COUNT+other,peer)
                for i,at in enumerate(ordered[extra:extra+peer]):put(runs.VEC+other+i*8,at,1)
            want=[1,37,38,49,512,513][trial] if trial<6 else rng.randint(1,cap)
            put(j.NEED+shift,want);put(j.BUDGET+shift,4096)
            expected=oracle(used,want,cap,511)
            result=fn(c.addressof(state))
            if expected is None:
                assert result==-28,(trial,lane,result)
                totals[2]+=1
            else:
                assert result==0
                plan=[struct.unpack_from('<II',state,runs.VEC+shift+8*i) for i in range(get(runs.COUNT+shift))]
                assert plan==expected and get(j.START+shift)==plan[0][0]
                inline=36-extra-max(0,peer-1)
                spilled=(len(plan)-1+12)//13 if len(plan)>inline+1 else 0
                assert get(runs.EXCOUNT+shift)==spilled
                reserved=[struct.unpack_from('<Q',state,runs.EXLIST+shift+i*8)[0] for i in range(spilled)]
                assert reserved==[c.addressof(state)+j.ENT+(1023-i)*128 for i in range(spilled)]
                totals[len(plan)>1]+=1
        print('SLOT',lane+1,'passed',trial+1)
    print('PASS native plans',sum(totals),'contiguous fragmented refused',*totals)

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
