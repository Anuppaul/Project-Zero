"""External catalog extraction from the two exact frozen archives only."""
import gzip,hashlib,io,struct,tarfile
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parent.parent
PINS={
 1:("r28a",119996,"b177b1d65740dc0484c9ea20365aef4bc59a250efc82c23636d6779f176e414f","3835ab2c65683bbc70c5b6d4280e6f161a0a51cacf30627bdab888aecc30a008",28,89),
 2:("r28e",112853,"1362c6ee85e27506fa15da373470dffd3a466d175774afddea5bd4476a26eb64","eded7401ba5a3904c5de6caf9af4c70049651afa5381db9bd3025c9552ca9312",29,91),
}
def sha(b):return hashlib.sha256(b).hexdigest()
def catalog(i):
    folder,n,ch,dh,nd,nf=PINS[i]
    tag=f"1.0.0-rc.{i}-lab"
    dest=f"project-zero-dbes-{tag}-linux-x86_64"
    names=[f".pz-dbes-stage-{tag}",dest,f".pz-dbes-retained-{tag}"]
    raw=(ROOT/folder/"dist"/(dest+".tar.gz")).read_bytes()
    assert len(raw)==n and sha(raw)==ch
    plain=gzip.decompress(raw);assert len(plain)==604160 and sha(plain)==dh
    ds={};fs={};seen=set();body=None
    with tarfile.open(fileobj=io.BytesIO(plain),mode="r:") as t:
        for m in t:
            assert m.name==dest or m.name.startswith(dest+"/")
            p=m.name[len(dest):].lstrip("/")
            assert p not in seen and (not p or (not PurePosixPath(p).is_absolute() and all(x not in ("",".","..") for x in p.split("/"))))
            assert p=="" or p.rpartition("/")[0] in ds
            seen.add(p)
            if m.isdir():
                assert m.mode==(0o755 if p else 0o700);ds[p]=m.mode
            else:
                assert m.isfile() and p and m.mode in (0o644,0o755)
                b=t.extractfile(m).read();assert len(b)==m.size and b==plain[m.offset_data:m.offset_data+m.size]
                fs[p]=(m.offset_data,m.size,m.mode,sha(b))
                if p=="r26a/fixtures/catalog.pzc":
                    count=struct.unpack_from("<I",b,12)[0];body=b[24+56*count:24+56*count+965]
    assert len(ds)==nd and len(fs)==nf and list(ds)[0]=="" and body is not None
    assert len(body)==965 and sha(body)=="e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000"
    return names,list(ds),ds,fs,body
