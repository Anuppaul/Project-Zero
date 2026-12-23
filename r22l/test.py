import ctypes as c,mmap,subprocess as sp,sys,csv,time,statistics,os
from vectors import R,packet,signer,key,public,packages
s=c.CDLL('libsodium.so.23')
assert s.sodium_init()>=0
lib=c.CDLL(None)
def bind(path,*args):
    b=path.read_bytes()
    m=mmap.mmap(-1,len(b),prot=3)
    m.write(b)
    p=c.addressof(c.c_char.from_buffer(m))
    assert lib.mprotect(c.c_void_p(p),len(b),5)==0
    return m,c.CFUNCTYPE(c.c_int,*args)(p)
args=(c.c_void_p,c.c_size_t,c.c_void_p)
mem,v=bind(R/'verify.bin',*args)
sha_mem,sha=bind(R.parent/'r22i/sha256.bin',*args)
cb=s.crypto_sign_verify_detached
def check(b):
    return v(b,len(b),cb)
def cli(b):
    r=sp.run([R/'verify'],input=b,capture_output=True,timeout=3)
    assert not r.stdout and not r.stderr
    return r.returncode
def flip(b,i):
    j=i//8
    return b[:j]+bytes([b[j]^(1<<(i%8))])+b[j+1:]
def tests():
    assert v(None,6479,cb)==v(packet(0),6479,None)==1
    for i in range(2):
        b=packet(i)
        assert b[:144]==(R/f'v{i}.manifest').read_bytes()
        assert check(b)==cli(b)==0
        key.public_key().verify(b[80:144],b[:80])
        for bit in range(144*8):assert check(flip(b,bit))==1
        for j in range(6335):assert check(flip(b,(144+j)*8))==1
        for size in range(len(b)):assert v(b,size,cb)==1
        msg=b[:80]
        other=signer(1)
        wrong=msg[:8]+public(other)+msg[40:]
        rejected=[b'',b[:-1],b+b'x',b[:144],b[:144]+packages[1-i],
                  msg+other.sign(msg)+b[144:],wrong+other.sign(wrong)+b[144:],
                  msg+bytes(64)+b[144:],msg+bytes([255])*64+b[144:],
                  msg+packet(1-i)[80:144]+b[144:]]
        for offset in (0,8,40,41,44,48,79):
            bad=flip(msg,offset*8)
            rejected.append(bad+key.sign(bad)+b[144:])
        for bad in rejected:assert check(bad)==cli(bad)==1
    print('PASS 2 approved vectors, 2304 message/signature bit changes, 12670 payload changes, 12958 shorter sizes, 34 dual CLI/ABI negatives, 2 null arguments')
    p=sp.Popen([R/'verify'],stdin=sp.PIPE)
    try:
        time.sleep(.03)
        maps=__import__('pathlib').Path(f'/proc/{p.pid}/maps').read_text().splitlines()
        for name in ('libsodium','libc.so','ld-linux','/verify'):
            rows=[x for x in maps if name in x]
            assert rows and all('rwx' not in x for x in rows)
            print(name,'file bytes',os.stat(rows[0].split()[-1]).st_size,'mapped file ranges',sum(int(x.split('-')[1].split()[0],16)-int(x.split('-')[0],16) for x in rows))
    finally:
        p.communicate(packet(0),timeout=3)
    assert p.returncode==0
def bench():
    rows=[]
    dst=c.create_string_buffer(32)
    for rep in (1,2):
        for trial in range(30):
            b=packet(trial%2)
            for name in (['sha','signed','launch'] if trial%2 else ['launch','signed','sha']):
                n=1 if name=='launch' else 100
                fn={'launch':lambda:cli(b),'signed':lambda:check(b),'sha':lambda:sha(packages[trial%2],6335,dst)}[name]
                t=time.perf_counter_ns()
                for _ in range(n):assert fn()==0
                rows.append((rep,trial,name,n,(time.perf_counter_ns()-t)/n/1000))
        for name in ('sha','signed','launch'):
            print(rep,name,'median us',round(statistics.median(r[-1] for r in rows if r[0]==rep and r[2]==name),3))
    with (R/'timings.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow(['repeat','trial','method','calls','us_per_call'])
        w.writerows(rows)
if __name__=='__main__':
    if sys.argv[1:]==['bench']:bench()
    else:tests()
