"""External Unicode 15.1 property packing. No runtime instruction generation."""
import hashlib,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'r30ch'))
from ucd_data import properties as old_properties,rows,range_,ID,CLASSES
NOTICE="# Normalized Unicode 15.1.0 data. Copyright 2023 Unicode, Inc. See ../../r30ch/UNICODE-LICENSE.txt.\n"
SOURCES={'EastAsianWidth.txt':'b08191401dc125f4e84ef262a95754faae6b737c79538e17ea9664a63434e94e','extracted/DerivedGeneralCategory.txt':'760720ac034f96b630a3055879a744e0907184e8aa811e89ba34583a7a487e85'}
def extract(root):
    for p,sha in SOURCES.items():assert hashlib.sha256((root/p).read_bytes()).hexdigest()==sha
    for p,name,allowed in [('EastAsianWidth.txt','eaw.txt',{'F','W','H'}),('extracted/DerivedGeneralCategory.txt','gc.txt',{'Pi','Pf','Mn','Mc'})]:
        (HERE/'ucd'/name).write_text(NOTICE+'\n'.join(';'.join(r) for r in rows(root/p) if r[1] in allowed)+'\n')
def properties():
    a=list(old_properties())
    for r,c in rows(HERE/'ucd/eaw.txt'):
        lo,hi=range_(r);assert c in {'F','W','H'}
        for i in range(lo,hi+1):a[i]|=128
    for r,c in rows(HERE/'ucd/gc.txt'):
        lo,hi=range_(r)
        for i in range(lo,hi+1):
            # Only SA needs GC Mn/Mc; QU only needs initial/final distinction.
            if a[i]&63==ID['SA'] and c in {'Mn','Mc'}:a[i]|=1024
            elif a[i]&63==ID['QU'] and c in {'Pi','Pf'}:a[i]|=256 if c=='Pi' else 512
    return a
def asset():
    a=properties();r=[(0,a[0])]
    for i in range(1,len(a)):
        if a[i]!=a[i-1]:r.append((i,a[i]))
    return struct.pack('<8sII',b'PZLX151\0',len(r),0)+b''.join(struct.pack('<II',*q) for q in r)
if __name__=='__main__':extract(Path(sys.argv[1]));print(len(asset()),(len(asset())-16)//8)
