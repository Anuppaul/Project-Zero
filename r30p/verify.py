"""External packing and differential verification for the scalar preedit ABI."""
import ctypes as C, hashlib, mmap, pathlib, random, sys, time, statistics
D=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'r30next'))
import gtk_oracle as live
if not __debug__: raise SystemExit('Assertions required')
base=pathlib.Path(sys.argv[1]).resolve()
old=live.native_ime
maps=[]
def load(folder):
    src=(folder/'287.bin').read_bytes()
    assert hashlib.sha256(src).hexdigest()==live.PIN
    code=bytes.fromhex((D/'bridge.hex').read_text())+src
    assert code==(D/"preedit.bin").read_bytes() and hashlib.sha256(code).hexdigest()=="b953073896223460ccb92dcb779a1db17dd77b059088003d715db905aac4d85a"
    buf=mmap.mmap(-1,len(code),prot=3)
    buf.write(code)
    ptr=C.addressof(C.c_char.from_buffer(buf))
    assert C.CDLL(None).mprotect(C.c_void_p(ptr),len(code),5)==0
    return buf,C.CFUNCTYPE(C.c_int64,live.P,live.U,live.P,live.Q,live.U,live.U)(ptr)
m,fn=load(base)
orig,ref=old(base)
icu=live.Graphemes()
rng=random.Random(30288)
count=0
times=[]
for text in ['', 'Aকি', 'ক্ষি', 'e\u0301', 'x'*1024, 'ক'*341+'X']+[''.join(rng.choices(['a','B','ক','ি','্','ষ','০','\u0301',' '],k=rng.randrange(25))) for _ in range(500)]:
    data=text.encode()
    stops=set(icu.stops(data))
    for pos in range(len(text)+2):
        a=C.create_string_buffer(2068)
        b=C.create_string_buffer(2068)
        assert fn(a,1,b'Q',1,0,0)==ref(b,1,b'Q',1,0,0)==1
        offset=len(text[:pos].encode()) if pos<=len(text) else len(data)+1
        expected=ref(b,0,data,len(data),offset,0)
        start=time.perf_counter_ns()
        got=fn(a,0,data,len(data),pos,0)
        times.append(time.perf_counter_ns()-start)
        assert got==expected==(1 if offset in stops else -22) and a.raw==b.raw
        count+=1
for s,n,p in [(None,1,0),(b'x',1025,0),(b'',0,2**32-1),(b'\xc0\x80',2,1),(b'\0',1,0),(b'\xed\xa0\x80',3,0),(b'\xf0',1,0),(2**64-1,2,1)]:
    a=C.create_string_buffer(2068)
    assert fn(a,0,s,n,p,0)==-22 and a.raw==bytes(2068)
print(count,'comparisons, 8 refusals, median ns incl ctypes',statistics.median(times))
icu.close()
# Existing GTK oracle keeps byte offsets for CLI replay. Feed scalar positions
# directly to the new entry at the native call boundary.
live.native_ime=load
original=live.LiveState.transition
def transition(self,op,text='',a=0,b=0):
    native=self.ime
    if op==0:
        def scalar(state,action,data,n,offset,anchor):
            return native(state,action,data,n,self.gtk_position,anchor)
        self.ime=scalar
    try: return original(self,op,text,a,b)
    finally: self.ime=native
live.LiveState.transition=transition
preedit=live.LiveState.preedit
def capture(self,text,pos):
    self.gtk_position=pos
    preedit(self,text,pos)
live.LiveState.preedit=capture
live.main()
