"""Independent binary, Python wave and FFmpeg checks of the native multimedia ABI."""
import ctypes as C
import io,json,mmap,random,struct,subprocess,sys,wave
from pathlib import Path

D=Path(sys.argv[1]);rng=random.Random(30267)
P=C.c_void_p;Q=C.c_uint64;U=C.c_uint32
maps=[]
def routine(n):
    raw=(D/f'{n}.bin').read_bytes()
    m=mmap.mmap(-1,len(raw),prot=3);m.write(raw);maps.append(m)
    p=C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(p),Q(len(raw)),5)==0
    return C.CFUNCTYPE(C.c_int64,P,Q,P,Q,U,U)(p)
f={n:routine(n) for n in range(267,271)}

def cli(n,mode,config,data,accepted=True):
    packet=struct.pack('<III',n,mode,config)+data
    p=subprocess.run([D/'media-io'],input=packet,capture_output=True,timeout=6)
    assert p.returncode==(0 if accepted else 1) and not p.stderr,(n,mode,config,p.returncode)
    if not accepted:assert not p.stdout
    return p.stdout

def ff(b,*args):
    return subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i','pipe:0','-threads','1',*args,'pipe:1'],input=b,timeout=10)

def ok(n,c,data):
    payload=cli(n,0,c,data)
    assert cli(n,1,c,payload)==data
    return payload

def refuse(n,mode,c,b,cap=4096):
    target=(C.c_ubyte*(cap+16))()
    C.memset(target,165,len(target))
    assert f[n](C.byref(target,8),cap,b,len(b),mode,c)==-22,(n,c,len(b),mode)
    assert bytes(target)==b'\xa5'*len(target)

def packed(rgb):
    return bytes(x for i in range(0,len(rgb),3) for x in (rgb[i+2],rgb[i+1],rgb[i],0))

for w,h in [(1,1),(2,17),(63,47),(257,1),(320,240)]:
    rgb=rng.randbytes(w*h*3);pix=packed(rgb)
    assert ok(267,0,pix)==rgb
    bmp=ok(268,w+(h<<16),pix)
    header=struct.pack('<2sIHHIIiiHHIIiiII',b'BM',54+len(pix),0,0,54,40,w,-h,1,32,0,len(pix),0,0,0,0)
    assert bmp==header+pix
    assert ff(bmp,'-pix_fmt','rgb24','-f','rawvideo')==rgb

for rate in (8000,44100,48000,192000):
    for ch in (1,2):
        # Isolated single-sample impulses amid zeros. No music or speech.
        data=(struct.pack('<h',-1234)+bytes(2*ch-2))+bytes(2*ch*4000)
        cfg=(ch<<24)+rate
        wav=ok(269,cfg,data)
        with wave.open(io.BytesIO(wav)) as rd:
            assert (rd.getnchannels(),rd.getsampwidth(),rd.getframerate(),rd.getnframes())==(ch,2,rate,4001)
            assert rd.readframes(4001)==data
        stream=io.BytesIO()
        with wave.open(stream,'wb') as wr:
            wr.setnchannels(ch);wr.setsampwidth(2);wr.setframerate(rate);wr.writeframes(data)
        assert cli(269,1,cfg,stream.getvalue())==data

# Across frame boundaries, preserve pixel orientation, frame order and sample alignment.
colors=[];audio=[]
for i in range(25):
    colors.append(b''.join(bytes((x*4,y*5,i*10,255)) for y in range(48) for x in range(64)))
    audio.append(bytes(640) if i!=13 else struct.pack('<h',173)+bytes(638))
raw=b''.join(c+s for c,s in zip(colors,audio))
avi=ok(270,0,raw)
assert len(avi)==324+25*12944
assert ff(avi,'-map','0:v:0','-pix_fmt','bgra','-f','rawvideo')==b''.join(colors)
assert ff(avi,'-map','0:a:0','-f','s16le')==b''.join(audio)
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json','pipe:0'],input=avi,timeout=8))
v,s=probe['streams']
assert (v['codec_name'],v['width'],v['height'],v['r_frame_rate'],v['nb_frames'])==('rawvideo',64,48,'25/1','25')
assert (s['codec_name'],s['channels'],s['sample_rate'],s['nb_frames'])==('pcm_s16le',1,'8000','8000')

# Every canonical header byte and every frame chunk header is checked before output.
for n,c,b,count in [(268,65537,ok(268,65537,bytes(4)),54),(269,16785216,ok(269,16785216,bytes(2)),44),(270,0,avi,324)]:
    for i in range(count):
        bad=bytearray(b);bad[i]^=1
        refuse(n,1,c,bytes(bad),len(b))
    for bad in [b[:-1],b+b'x']:refuse(n,1,c,bad,len(b))
for k in range(25):
    for pos in (324+k*12944,324+k*12944+12296):
        for offset in (0,4):
            bad=bytearray(avi);bad[pos+offset]^=1
            refuse(270,1,0,bytes(bad),len(raw))

for n,c,data in [(267,0,b'rgb0'),(268,65537,b'bgr0'),(269,16785216,b'\0\0'),(270,0,raw[:12928])]:
    encoded=cli(n,0,c,data)
    refuse(n,0,c,data,len(encoded)-1)
    refuse(n,1,c,encoded,len(data)-1)
    refuse(n,2,c,data)
    assert f[n](None,4096,data,len(data),0,c)==-22
    assert f[n](data,len(data),data,len(data),0,c)==-22
    assert f[n](1,1,None,1,0,c)==-22
    assert f[n](2**64-1,40000,data,len(data),0,c)==-22
for n,c,b in [(267,0,b'123'),(267,1,b'1234'),(268,0,b'1234'),(268,65537,b'123'),(269,8000,b'12'),(269,16785215,b'12'),(269,33562432,b'12'),(270,0,b'123')]:
    refuse(n,0,c,b)
    cli(n,0,c,b,False)
cli(271,0,0,b'1',False);cli(267,0,0,bytes(1048577),False);cli(267,0,0,b'',False)
for n,c,N,L in [(267,0,2**24,3*2**22),(268,2048+(2048<<16),2**24,2**24+54),(269,16785216,2**24,2**24+44),(270,0,1024*12928,1024*12944+324)]:
    raw=bytes(N);dest=C.create_string_buffer(L);restored=C.create_string_buffer(N)
    assert f[n](dest,L,raw,N,0,c)==L
    assert f[n](restored,N,dest,L,1,c)==N and restored.raw==raw
    del raw,dest,restored
print('N: RGB and BMP, 8 PCM WAV profiles, 25-frame AVI, 422 header mutations, 100 chunk mutations, four maximum-size round trips and FFmpeg pixel/sample agreement passed')
