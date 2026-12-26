"""Independent extended boundaries: native digest derivative, direct isolation and denials."""
import ctypes as C, mmap, hashlib, csv, os, pathlib, shutil, subprocess as sp, tempfile, stat, sys
from test import *
from verify_release import validate,verify_installed

def digest_call(code,data,logical_size=None):
 # External harness: write then RX (not RWX), invoke ABI directly.
 m=mmap.mmap(-1,4096,prot=mmap.PROT_READ|mmap.PROT_WRITE);m.write(code)
 anchor=C.c_char.from_buffer(m);addr=C.addressof(anchor);del anchor
 libc=C.CDLL(None,use_errno=True);assert libc.mprotect(C.c_void_p(addr),C.c_size_t(4096),mmap.PROT_READ|mmap.PROT_EXEC)==0
 try:
  f=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_size_t,C.c_void_p)(addr)
  src=C.create_string_buffer(data);dst=C.create_string_buffer(b'X'*32)
  ret=f(src,len(data) if logical_size is None else logical_size,dst)
  return ret,dst.raw[:32]
 finally:m.close()

def main():
 code=archive_sha_body();old=sha_body()
 assert len(code)==len(old)==965 and [i for i,(a,b) in enumerate(zip(code,old)) if a!=b]==[0x17]
 case('exact-single-byte-private-SHA-cap-derivative')
 for n in (0,1,55,56,63,64,65,127,128,1048575,1048576,1048577,D,4194303,4194304):
  b=(bytes(range(256))*((n+255)//256))[:n]
  assert digest_call(code,b)==(0,hashlib.sha256(b).digest()),n
  if n<=1048576:assert digest_call(old,b)==(0,hashlib.sha256(b).digest())
  else:assert digest_call(old,b)==(-1,b'X'*32)
  case('SHA256-independent-oracle-'+str(n))
 assert digest_call(code,b'',4194305)==(-1,b'X'*32);case('SHA-cap-overflow-no-read-no-write')
 f,ds,_=validate(COMP,CHASH,MHASH)
 with tempfile.TemporaryDirectory(dir=R.parent,prefix='.r28g-extra-') as td:
  base=pathlib.Path(td);p=base/'parent';p.mkdir(mode=0o700)
  s,d,r=(p/x for x in NAMES)
  for no in (319,57,434,283,286,322,258,17,72,73,436):
   check(invoke(p,INSTALL,['stage'],COMP,pre=lambda:install((no,))),b'')
   assert not list(p.iterdir()),no
   case('prestage-real-syscall-denial-'+str(no))
  # Exact FD3 type and argc/extra arguments.
  q=base/'not-dir';q.write_text('do not touch');fd=os.open(q,os.O_RDONLY)
  try:
   check(invoke(p,INSTALL,['admit'],COMP,fd=fd),b'');check(invoke(p,NATIVE,['inventory'],fd=fd),b'')
  finally:os.close(fd)
  assert q.read_text()=='do not touch';case('non-directory-FD3')
  for exe,args in ((INSTALL,[]),(INSTALL,['stage','extra']),(NATIVE,[]),(NATIVE,['inventory','extra'])):
   check(invoke(p,exe,args),b'');case(exe.name+'-argc-'+str(len(args)))
  # Native lifecycle executable from no-library/no-procfs chroot with only authorized FD3.
  jail=base/'jail';jail.mkdir()
  for x in (INSTALL,NATIVE):shutil.copyfile(x,jail/x.name);(jail/x.name).chmod(0o755)
  assert not (jail/'lib').exists() and not (jail/'proc').exists()
  def isolated(exe,args,data=b''):
   fd=os.open(p,os.O_DIRECTORY);dummy=None
   try:
    try:os.fstat(3)
    except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
    return sp.run(['unshare','-Urnpf','--kill-child','chroot',str(jail),'/'+exe.name,*args],input=data,capture_output=True,timeout=40,pass_fds=tuple({3,fd}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True),env={'PATH':os.environ['PATH']})
   finally:
    os.close(fd)
    if dummy is not None:os.close(dummy)
  check(isolated(INSTALL,['admit'],COMP),ADMIT);case('isolated-native-admission')
  check(isolated(INSTALL,['stage'],COMP),STAGED);verify_installed(f,ds,s);case('isolated-native-staging')
  ns_report=bytearray(report(p,[1,0,0]));struct.pack_into('<I',ns_report,36,0);check(isolated(NATIVE,['inventory']),bytes(ns_report));case('isolated-native-inventory')
  tk=token(s);check(isolated(NATIVE,['retain'],tk),b'RETAINED\n');check(isolated(NATIVE,['restore'],tk),b'RESTORED\n');case('isolated-native-recovery')
  check(isolated(INSTALL,['publish']),PUBLISHED);verify_installed(f,ds,d);case('isolated-native-publication')
  check(isolated(INSTALL,['sync-published']),('SYNCED '+DEST+'\n').encode());case('isolated-native-resync')
  def app(path,args=(),data=b''):
   return sp.run(['unshare','-Urnpf','--kill-child','chroot',str(d),'/'+path,*args],input=data,capture_output=True,timeout=20)
  import json
  sm=json.loads(f['sdk/manifest.json'][0])
  for x in sm['examples']:
   m=app('sdk/bin/pz-sdk',(x['pin'],),f['sdk/'+x['request']][0])
   check(m,f['sdk/'+x['elf']][0]);case('published-current-native-rebuild-'+x['name'])
  m=app('apps/csv-profile',data=b'a,b\n"",c\n')
  check(m,b'{"bytes":9,"rows":2,"fields":4,"empty_fields":1,"quoted_fields":1,"min_columns":2,"max_columns":2,"ragged_rows":0}\n');case('published-current-CSV')
  verify_installed(f,ds,d);case('published-tree-after-current-execution')
  # Frozen old manager refuses new archive, no residue, and new authority ignores legacy names.
  oldexe=ROOT/'r28e/dbes-deploy-rc2';assert sha(oldexe.read_bytes())=='6ff43c5f8f6acadfd893057d9fec659d5f760480eb7047178ae6900eec5f7698'
  before=snap(p);check(invoke(p,oldexe,['stage'],COMP),b'');assert snap(p)==before;case('old-RC2-deploy-refuses-1.1-archive')
  shutil.rmtree(d)
  # Unverified retain preserves actual bytes and permits a clean independent stage;
  # retained slot collision and unsafe roots never replaced.
  s.mkdir(mode=0o700);(s/'residue').write_bytes(b'unverified');tk=token(s)
  cmd(p,'retain',tk,b'RETAINED\n',NATIVE);inv(p,[0,0,2]);cmd(p,'restore',tk,exe=NATIVE);assert (r/'residue').read_bytes()==b'unverified'
  cmd(p,'stage',COMP,STAGED);cmd(p,'retain',token(s),exe=NATIVE);assert (r/'residue').read_bytes()==b'unverified'
  cmd(p,'publish',want=PUBLISHED);inv(p,[0,1,2]);assert token(r)==tk and (r/'residue').read_bytes()==b'unverified';case('retain-incomplete-stage-retry-without-residue-overwrite')
  # Read-only sync/inspect refuses ambiguous stage plus final even if both exact.
  exact(s);before=snap(p);cmd(p,'sync-published');cmd(p,'inspect');assert snap(p)==before;case('ambiguous-exact-stage-and-published-refusal')
  shutil.rmtree(s);shutil.rmtree(d);shutil.rmtree(r)
  # Actual root/child directory mutations and strict read-only inspect.
  exact(s);before=snap(p);check(invoke(p,INSTALL,['inspect'],pre=lambda:install(readonly=True)),OBS_STAGE);assert snap(p)==before;case('inspect-read-only-syscall-filter')
  s.chmod(0o755);cmd(p,'inspect');cmd(p,'publish');inv(p,[3,0,0]);cmd(p,'retain',token(s),exe=NATIVE);s.chmod(0o700);case('stage-root-mode-refusal')
  (s/'extra-dir').mkdir();cmd(p,'publish');inv(p,[2,0,0]);(s/'extra-dir').rmdir();case('unexpected-directory-refusal')
  child=s/DIRS[-1];backup=base/'moved-child';child.rename(backup);cmd(p,'publish');inv(p,[2,0,0]);backup.rename(child);case('missing-child-directory-refusal')
  oldroot=base/'oldroot';tk=token(s);s.rename(oldroot);exact(s);assert token(s)!=tk;cmd(p,'retain',tk,exe=NATIVE);assert oldroot.exists() and s.exists();shutil.rmtree(oldroot);shutil.rmtree(s);case('stale-guard-after-root-replacement')
  # Restore cannot target a conflicting stage; stale tokens cannot move any root.
  exact(s);tk=token(s);cmd(p,'retain',tk,b'RETAINED\n',NATIVE)
  s.mkdir(mode=0o700);cmd(p,'restore',tk,exe=NATIVE);assert token(r)==tk;s.rmdir();cmd(p,'restore',b'\0'*16,exe=NATIVE);assert token(r)==tk
  check(invoke(p,NATIVE,['restore'],tk,pre=lambda:install((74,))),b'');assert token(s)==tk and not r.exists();cmd(p,'publish',want=PUBLISHED);shutil.rmtree(d);case('restore-collision-stale-token-no-overwrite-and-fsync-recovery')
  # Wrong root permissions and symlink at retained slot block the transfer.
  exact(s);tk=token(s);r.symlink_to(base);cmd(p,'retain',tk,exe=NATIVE);assert r.is_symlink();r.unlink();r.mkdir(mode=0o755);cmd(p,'retain',tk,exe=NATIVE);assert token(s)==tk;r.rmdir();shutil.rmtree(s);case('unsafe-retained-slot-refusal')
 with (pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'extra-cases.csv').open('w',newline='') as out:
  w=csv.writer(out);w.writerow(['case','result']);w.writerows(cases)
 print(f'{len(cases)} extended case groups passed')
if __name__=='__main__':main()
