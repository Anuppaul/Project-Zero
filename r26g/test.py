"""External independent archive, isolated native rebuild and runtime acceptance."""
import argparse,csv,gzip,hashlib,io,json,os,random,struct,subprocess as sp,tarfile,tempfile,time
from pathlib import Path
from verify_archive import validate,extract
def sha(b):return hashlib.sha256(b).hexdigest()
def crc32c(data):
    c=0xffffffff
    for b in data:
        c^=b
        for _ in range(8):c=(c>>1)^(0x82f63b78 if c&1 else 0)
    return c^0xffffffff
def record(gen,key,data):
    b=bytearray(4096);struct.pack_into('<QI4sQII',b,0,gen,1,b'PZT1',key,len(data),0)
    b[32:32+len(data)]=data;struct.pack_into('<I',b,4092,crc32c(b[:4092]));return bytes(b)
def receipt(b):
    h=14695981039346656037
    for x in b:h=((h^x)*1099511628211)&0xffffffffffffffff
    return struct.pack('<QQ',len(b),h)+b
def archive_variant(files, change=None):
    out=io.BytesIO()
    with tarfile.open(fileobj=out,mode='w',format=tarfile.USTAR_FORMAT) as t:
        for name,(b,mode) in sorted(files.items()):
            m=tarfile.TarInfo(name);m.size=len(b);m.mode=mode
            if change:change(m)
            t.addfile(m,io.BytesIO(b))
    return gzip.compress(out.getvalue(),mtime=0)
def main():
    p=argparse.ArgumentParser();p.add_argument('--dist',type=Path,required=True);p.add_argument('--root',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--gui-report',type=Path,required=True);o=p.parse_args()
    dist=o.dist.resolve();root=o.root.resolve();rows=[]
    def ok(x):rows.append((x,'PASS'))
    names=dict((n,h) for h,n in [line.split() for line in (dist/'SHA256SUMS').read_text().splitlines()])
    arch=next(n for n in names if n.endswith('.tar.gz'));raw=(dist/arch).read_bytes();pin=names[arch];mpin=names['manifest.json']
    files,manifest=validate(raw,pin,mpin);assert files['manifest.json'][0]==(dist/'manifest.json').read_bytes()
    assert manifest['canonical_sha256']=='361f0ef9624cdeac97b35eef6df4919ed94fc7bdc7ccb7c42655dec5eae8d105'
    assert len(manifest['examples'])==10 and len(manifest['catalogs'])==6
    ok('exact-archive-manifest-pins')
    def refused(b,ap,mp,label):
        try:validate(b,ap,mp)
        except (ValueError,OSError,KeyError,TypeError,tarfile.TarError,EOFError):ok(label);return
        raise AssertionError('unexpected acceptance '+label)
    refused(raw,'0'*64,mpin,'wrong-archive-pin')
    refused(raw,pin,'0'*64,'wrong-manifest-pin')
    bad=bytearray(raw);bad[len(bad)//2]^=1;refused(bytes(bad),pin,mpin,'corrupt-archive')
    refused(raw[:-1],pin,mpin,'truncated-archive')
    def badfiles(label,transform,change=None):
        f=files.copy();transform(f);b=archive_variant(f,change);refused(b,sha(b),mpin,label)
    badfiles('re-pinned-altered-executable',lambda f:f.update({'bin/pz-sdk':(f['bin/pz-sdk'][0]+b'x',0o755)}))
    badfiles('re-pinned-missing-file',lambda f:f.pop('examples/text-summary'))
    badfiles('re-pinned-extra-file',lambda f:f.update({'extra':(b'x',0o644)}))
    badfiles('traversal',lambda f:f.update({'../escape':(b'x',0o644)}))
    badfiles('absolute-path',lambda f:f.update({'/escape':(b'x',0o644)}))
    badfiles('wrong-mode',lambda f:f.update({'examples/add64':(f['examples/add64'][0],0o644)}))
    badfiles('unsafe-owner',lambda f:None,lambda m:setattr(m,'uid',1) if m.name=='bin/pz-sdk' else None)
    badfiles('unsafe-link',lambda f:f.update({'evil':(b'',0o644)}),lambda m:(setattr(m,'type',tarfile.SYMTYPE),setattr(m,'linkname','../escape')) if m.name=='evil' else None)
    badfiles('duplicate-path',lambda f:f.update({'aaa':(b'x',0o644)}),lambda m:setattr(m,'name','LICENSE') if m.name=='aaa' else None)
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);j=t/'kit'
        try:extract(raw,'0'*64,mpin,j)
        except ValueError:assert not j.exists();ok('invalid-archive-no-extraction')
        else:raise AssertionError('invalid archive extracted')
        assert extract(raw,pin,mpin,j)==manifest;ok('clean-extract')
        try:extract(raw,pin,mpin,j)
        except FileExistsError:ok('no-replace-existing-directory')
        else:raise AssertionError('existing path accepted')
        for name,(b,mode) in files.items():
            assert (j/name).read_bytes()==b and (j/name).stat().st_mode&0o777==mode
        ok('all-installed-hashes-and-modes')
        # All builds/CLI examples execute in a fresh no-library/no-procfs chroot.
        assert not (j/'proc').exists() and not (j/'lib64').exists()
        (j/'rebuilt').mkdir(mode=0o700)
        def run(name,argv=(),data=b'',fds=()):
            return sp.run(['unshare','-Urnpf','--kill-child','chroot',str(j),'/'+name,*argv],input=data,capture_output=True,timeout=20,pass_fds=tuple(fds),cwd=j)
        def expect(r,code=0,out=b'',err=b''):
            assert (r.returncode,r.stdout,r.stderr)==(code,out,err),(r.args,r.returncode,r.stdout[:80],r.stderr[:150],code,out[:80],err)
        canonical=(j/manifest['canonical_catalog']).read_bytes()
        for e in manifest['examples']:
            name=e['name'];req=(j/e['request']).read_bytes();elf=(j/e['elf']).read_bytes()
            r=run('bin/pz-sdk',[e['pin']],req);expect(r,out=elf);ok('clean-native-rebuild-'+name)
            path=j/'rebuilt'/name;path.write_bytes(r.stdout);path.chmod(0o700)
            ins=run('bin/pz-core',['inspect'],elf);assert ins.returncode==0 and ins.stdout.startswith(b'PZINSP01');ok('strict-inspect-'+name)
            encoded=run('bin/pz-core',['encode'],elf);assert encoded.returncode==0
            expect(run('bin/pz-core',['decode'],encoded.stdout),out=elf);ok('representation-roundtrip-'+name)
            expect(run('bin/pz-sdk',['0'*64],req),4);ok('wrong-pin-'+name)
            cl=struct.unpack_from('<I',req,12)[0];q=bytearray(req[:40]);struct.pack_into('<I',q,12,len(canonical))
            q=bytes(q)+canonical+req[40+cl:]
            if e['canonical_compatible']:
                expect(run('bin/pz-sdk',[manifest['canonical_sha256']],q),out=elf);ok('canonical-rebase-identical-'+name)
            else:
                expect(run('bin/pz-sdk',[manifest['canonical_sha256']],q),6);ok('separate-add64-catalog-not-silently-admitted')
        # Prior Core orchestration remains compatible and scratch is controlled.
        req=(root/'r25g/fixtures/forward.pzir').read_bytes();want=(root/'r25g/fixtures/streamdigest-v2.elf').read_bytes()
        expect(run('bin/pz-core',['build'],req),out=want);assert not (j/'.pzflow-received').exists();ok('frozen-core-build-compatibility')
        for label,v in [('exportquery-v10','0'),('exportquery-v11','1')]:
            image=(j/f'lib/network-sdk-v1.{v}.bin').read_bytes()
            for i,off in enumerate((160,4384,4518,5360,5530),1):
                expect(run('rebuilt/'+label,data=struct.pack('<II',i,1)),out=hashlib.sha256(image[off:off+16]).digest());ok(f'{label}-export-{i}')
        expect(run('rebuilt/add64',data=struct.pack('<QQ',2**64-1,2)),out=struct.pack('<Q',1));ok('add64-actual')
        with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as dst:
            src.write(b'kit relay payload');src.seek(0)
            req=struct.pack('<8s6I2Q',b'PZIOREQ1',1,src.fileno(),dst.fileno(),17,1000,0,0,0)
            expect(run('rebuilt/native-relay',data=req,fds=(src.fileno(),dst.fileno())),out=struct.pack('<Q',17));dst.seek(0);assert dst.read()==b'kit relay payload';ok('native-relay-actual-file-copy')
            src.seek(0);req=struct.pack('<IiQqII',102,src.fileno(),3,1,0,0)
            expect(run('rebuilt/service-probe',data=req,fds=(src.fileno(),)),out=struct.pack('<qQ',3,0)+b'it ',err=b'R');ok('service-probe-actual-pread')
        for n in ('src','dst'):(j/n).mkdir(mode=0o700)
        data=b'kit note\0\xff';rec=record(1,42,data)
        expect(run('bin/store-commit',['/src'],rec));ok('actual-store-commit')
        argv=['/bin/store-get','/bin/local-exchange','/bin/store-commit','/lib/network-sdk-v1.1.bin','/src','/dst']
        expect(run('rebuilt/note-mirror',argv,struct.pack('<8sQQQ',b'PZMIRR01',1,1,42)),out=receipt(data));ok('actual-note-mirror')
        expect(run('bin/store-get',['/dst'],struct.pack('<QQ',1,42)),out=data);ok('actual-store-readback')
        expect(run('bin/store-check',['/dst']));expect(run('bin/store-recover',['/dst']));expect(run('bin/store-snapshot',['/dst']),out=b'PZTV1\0\0\0'+struct.pack('<Q',1)+rec);ok('actual-store-check-recover-snapshot')
        data='বাংলা\n😀'.encode()
        expect(run('rebuilt/textcount',data=data),out=struct.pack('<q',len(data.decode())));ok('actual-textcount')
        expect(run('rebuilt/text-summary',data=data),out=struct.pack('<QQQ',len(data),len(data.decode()),data.count(b'\n')));ok('actual-text-summary')
        # Actual authenticated Xorg on separately isolated network namespace.
        rr=sp.run(['unshare','-Urn','python3',str(root/'r26e/gui_test.py'),str(j/'rebuilt/signal-panel'),str(o.gui_report.resolve())],capture_output=True,timeout=45)
        assert rr.returncode==0,(rr.stdout,rr.stderr)
        lines=o.gui_report.read_text().splitlines();assert len(lines)==9;ok('actual-signal-panel-live-xorg-9-groups')
        # New app independent hashlib and Unicode oracle. More cases on host
        # reviewed binary to exercise real runtime without per-case chroot churn.
        exe=j/'rebuilt/text-fingerprint';rng=random.Random(26007)
        def oracle(b):
            if len(b)>65536:return 2,b''
            try:s=b.decode('utf-8','strict')
            except UnicodeError:return 4,b''
            return 0,struct.pack('<QQ',len(b),len(s))+hashlib.sha256(b).digest()
        values=[b'',b'\0',b'hello',data,b'\xff',b'\xc0\x80',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'a'*65536,b'a'*65537,'😀'.encode()*16384,b'\xff'*65537]
        for i,b in enumerate(values):
            code,want=oracle(b);expect(run('rebuilt/text-fingerprint',data=b),code,want);ok(f'fingerprint-isolated-boundary-{i}')
        for i in range(180):
            b=''.join(chr(rng.choice([10,rng.randrange(0,0xd800),rng.randrange(0xe000,0x110000)])) for _ in range(rng.randrange(0,500))).encode()
            for kind,data in [('valid',b),('random',rng.randbytes(rng.randrange(0,500)))]:
                p=sp.run([exe],input=data,capture_output=True,timeout=5);code,want=oracle(data);expect(p,code,want);ok(f'fingerprint-{kind}-{i}')
        expect(sp.run([exe,'extra'],input=b'',capture_output=True,timeout=5),1);ok('fingerprint-usage')
        with open('/dev/full','wb') as full:
            p=sp.run([exe],input=b'a',stdout=full,stderr=sp.PIPE,timeout=5);assert p.returncode==3 and not p.stderr
        ok('fingerprint-output-enospc')
        # Kernel denial helper is frozen R26-F external test-only instrumentation.
        import importlib.util
        spec=importlib.util.spec_from_file_location('r26f_test',root/'r26f/test.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        for tag,n,arg,val,error,status in [('acquire',9,1,65537,12,3),('dup',72,1,1030,24,3),('release',11,1,65537,1,5),('close',3,0,3,5,5)]:
            p=sp.run([exe],input=b'a',capture_output=True,timeout=5,preexec_fn=lambda:module.deny(n,arg,val,error));expect(p,status);ok('fingerprint-kernel-denied-'+tag)
        assert not (j/'proc').exists() and not (j/'lib64').exists();ok('isolated-kit-no-procfs-no-shared-runtime')
    with o.report.open('w',newline='') as out:
        w=csv.writer(out,lineterminator='\n');w.writerow(['case','result']);w.writerows(rows)
    print(len(rows),'integrated case groups passed (nine live GUI checks grouped)')
if __name__=='__main__':main()
