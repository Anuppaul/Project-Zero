from pathlib import Path
import hashlib, struct, subprocess as sp, time, statistics, random, csv
D=Path('project-zero-expanded-r30n-lab-linux-x86_64/examples')
fmt=lambda n: struct.pack('<I',n)
def varint(n):
 out=[]
 while n>=128:out.append((n&127)|128); n>>=7
 return bytes(out+[n])
text='Project Zero বাংলা ১২৩'.encode(); scalar=sorted(set(map(ord,text.decode()))); index=struct.pack('<IIQ',len(text),len(scalar),sum(scalar))+b''.join(map(varint,scalar))
nums=list(range(256)); sq=struct.pack('<II'+'I'*256,256,0,*nums)
msg='Project Zero বাংলা'.encode(); ime=struct.pack('<4I',1,len(msg),0,0)+msg
state=struct.pack('<5I1024s1024s',len(msg),len(msg),len(msg),0,0,msg,b'')
raw=bytes(65536); wav=struct.pack('<4sI4s4sIHHIIHH4sI',b'RIFF',len(raw)+36,b'WAVE',b'fmt ',16,1,1,8000,16000,2,16,b'data',len(raw))+raw
# Paint previously replayed the exhaustive pinned independent native pixel oracle.
paint=sp.check_output([D/'paint']); assert len(paint)==256*192*4

def square(b):
 a,z,p,q,*out=struct.unpack('<4I'+'Q'*256,b); return a+z==256 and a and z and p>0 and q>0 and p!=q and out==[n*n for n in nums]
cases={'paint':(b'',lambda b:b==paint),'text-index':(text,lambda b:b==index),'square-pool':(sq,square),'ime-edit':(ime,lambda b:b==state),'media-io':(struct.pack('<III',269,0,16785216)+raw,lambda b:b==wav)}
rng=random.Random(30); times={n:[] for n in cases}; rows=[]
for i in range(35):
 order=list(cases);rng.shuffle(order)
 for name in order:
  data,check=cases[name];start=time.perf_counter_ns();p=sp.run([D/name],input=data,capture_output=True,timeout=5);end=time.perf_counter_ns();assert p.returncode==0 and not p.stderr and check(p.stdout),name
  if i>=5: times[name].append((end-start)/1e6);rows.append((i-4,name,(end-start)/1e6,len(p.stdout)))
with open('benchmark.csv','w') as f:
 w=csv.writer(f);w.writerow(('trial','application','wall_ms','output_bytes'));w.writerows(rows)
for n,t in times.items():print(f'{n}: 30 measured launches (five warmups), median {statistics.median(t):.3f} ms, p95 nearest-rank {sorted(t)[28]:.3f} ms, min {min(t):.3f} ms, max {max(t):.3f} ms')
