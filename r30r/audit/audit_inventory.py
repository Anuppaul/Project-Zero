#!/usr/bin/env python3
"""Independent Q provenance and declared application selection audit.
Usage: audit_inventory.py KIT_ROOT SOURCE_ROOT OUTPUT_TSV
SOURCE_ROOT contains exact pinned R30-Q recipes; no runtime generation.
"""
from pathlib import Path
import csv,hashlib,struct,sys
if len(sys.argv)!=4 or not __debug__:
    raise SystemExit('usage: audit_inventory.py KIT_ROOT SOURCE_ROOT OUTPUT_TSV; assertions required')
kit,root,out=map(lambda x:Path(x).resolve(),sys.argv[1:])
here=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=(kit/'catalogs/expanded.pzc').read_bytes()
assert sha(raw)=='471e1115500bac5c47ee34be2c2c901d7f7552cd131f078519a809cf6e610358'
magic,version,n,total,res=struct.unpack_from('<8s4I',raw)
start=24+n*56
assert (magic,version,n,total,res)==(b'PZCAT01\0',1,169,len(raw)-start,0)
rows={};inventory=['id version bytes alignment permission sha256'];descriptors={}
for i in range(n):
    desc=raw[24+56*i:24+56*(i+1)]
    k,v,size,align,mode,res,digest=struct.unpack('<6I32s',desc)
    b=raw[start:start+size];start+=size
    assert k not in rows and size and len(b)==size and sha(b)==digest.hex() and v==1 and not res and mode in (0,1) and align and not align&(align-1)
    rows[k]=(v,b,align,mode,digest.hex());descriptors[k]=desc
    inventory.append(f'{k} {v} {size} {align} {("RX","R")[mode]} {digest.hex()}')
assert start==len(raw) and list(rows)==sorted(rows)
assert '\n'.join(inventory)+'\n'==(kit/'abi/inventory.txt').read_text()
keys=list(rows)[:168];payload=b''.join(rows[k][1] for k in keys)
prior=b'PZCAT01\0'+struct.pack('<4I',1,len(keys),len(payload),0)+b''.join(descriptors[k] for k in keys)+payload
assert sha(prior)=='533a583a96b2ddd9c1ad4db712ab8097c08befaa50ce3d0955ed6332b384b02d'
manifest={}
for line in (kit/'SHA256SUMS').read_text().splitlines():
    digest,name=line.split('  ',1);p=Path(name)
    assert len(digest)==64 and not p.is_absolute() and '..' not in p.parts and name not in manifest
    target=kit/p;assert target.is_file() and not target.is_symlink() and sha(target.read_bytes())==digest
    manifest[name]=digest
assert len(manifest)==74
assert not any(p.is_symlink() for p in kit.rglob('*'))
assert {'SHA256SUMS',*manifest}=={str(p.relative_to(kit)) for p in kit.rglob('*') if p.is_file()}
provenance={}
for line in (here/'provenance-groups.tsv').read_text().splitlines():
    if line.startswith('#'):continue
    milestone,abi,evidence,items=line.split('\t')
    for item in items.split(';'):
        k,name=item.split(':',1);k=int(k)
        assert k not in provenance
        provenance[k]=(milestone,name,abi,evidence)
assert set(provenance)==set(rows)
pins={}
with (here/'source-pins.tsv').open() as f:
    for row in csv.DictReader(f,delimiter='\t'):
        assert row['path'] not in pins and len(row['git_blob_sha1'])==40
        pins[row['path']]=row['git_blob_sha1']
assert set(pins)=={p for _,_,abi,ev in provenance.values() for p in (abi,ev)}
# Get recipe-selected IDs; dynamic GTK host explicitly embeds 288, not a static selector row.
sys.path[:0]=[str(root/p) for p in ('r24a','r30next','r30gk','r30f','')]
from r30next import database, workers, media, display, textinput, card
from r30gk import motion,paint,library,files,net
from r30e import window as navigation
from r30f import window as preferences
recipes={m.name:m.code for m in (database,workers,media,display,textinput,card,motion,paint,library,files,net)}
recipes.update({'navigation-window':navigation.code,'preferences-window':preferences.code})
app_ids={name:tuple(fn()[2]) for name,fn in recipes.items()}
assert len(app_ids)==13 and app_ids['ime-edit']==(100,101,287)
app_ids['ime-scalar']=(100,101,288);app_ids['ime-window']=(288,)
files_={p.name for p in (kit/'examples').iterdir() if p.is_file() and p.suffix!='.bin'}
assert set(app_ids)==files_ and len(app_ids)==15
app_rows=[]
for name,ids in sorted(app_ids.items()):
    assert all(k in rows for k in ids) and len(ids)==len(set(ids))
    blob=(kit/'examples'/name).read_bytes()
    assert blob[:7]==b'\x7fELF\x02\x01\x01' and struct.unpack_from('<HH',blob,16)==(2,62)
    off=struct.unpack_from('<Q',blob,32)[0];stride,number=struct.unpack_from('<HH',blob,54)
    assert stride==56 and number
    seg=[struct.unpack_from('<II6Q',blob,off+i*stride) for i in range(number)]
    assert all(h[1]&3!=3 for h in seg)
    dynamic=any(h[0] in (2,3) for h in seg)
    assert dynamic==(name=='ime-window')
    for k in ids:
        _,body,align,mode,_=rows[k]
        assert any(h[0]==1 and h[1]==(4 if mode else 5) and any(blob[h[2]+i:h[2]+i+len(body)]==body for i in range((-h[3])%align,h[5]-len(body)+1,align)) for h in seg),(name,k,'aligned selection unavailable')
    app_rows.append((name,len(blob),'dynamic host' if dynamic else 'static native',sha(blob),','.join(map(str,ids))))
rawids=set()
for p in (kit/'examples').glob('*.bin'):
    k=int(p.stem);assert k in rows and p.read_bytes()==rows[k][1] and not p.stat().st_mode&0o111
    rawids.add(k)
# Containment is byte identity, not a semantic call graph.
contained={k:[j for j,(_,other,_,_,_) in rows.items() if k!=j and len(other)>=len(b) and b in other] for k,(_,b,_,_,_) in rows.items()}
with out.open('w',newline='') as f:
    w=csv.writer(f,delimiter='\t',lineterminator='\n')
    w.writerow(['id','version','permission','bytes','alignment','sha256','origin_milestone','component','abi_path','abi_git_blob_sha1','historical_evidence','evidence_git_blob_sha1','raw_bin_in_q_kit','q_direct_app_selections_or_embed','exact_body_in_other_ids_not_call_proof'])
    for k,(v,b,align,mode,digest) in rows.items():
        milestone,name,abi,ev=provenance[k]
        use=','.join(name for name,ids in sorted(app_ids.items()) if k in ids)
        w.writerow([k,v,'R' if mode else 'RX',len(b),align,digest,milestone,name,abi,pins[abi],ev,pins[ev],int(k in rawids),use,','.join(map(str,contained[k]))])
with out.with_name('consumers.tsv').open('w',newline='') as f:
    w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(['application','bytes','type','sha256','direct_record_ids_or_gtk_embed']);w.writerows(app_rows)
print('PASS',len(rows),'provenance records,',len(pins),'pinned ABI/evidence files,',len(manifest),'manifest members,',len(app_rows),'consumers,',len(rawids),'raw copies')
used=set(k for ids in app_ids.values() for k in ids)
print('Directly selected/embedded',len(used),'records; of remaining',len(rows)-len(used),'exact body occurrence in other catalog records',sum(bool(contained[k]) for k in rows if k not in used),'(NOT call proof)')
