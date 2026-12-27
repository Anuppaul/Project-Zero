"""Synthetic hostile wheel grammar tests, not independent wheel evidence."""
if not __debug__:raise RuntimeError('Assertions required')
import contextlib,csv,io,json,os,pathlib,stat,subprocess as sp,sys,tempfile,warnings,zipfile
import dependency_review as D
C=b'synthetic lab CA bytes, not an actual certificate\n'
R=D.DIST+'RECORD'
def refused(f):
 try:f()
 except (ValueError,OSError,zipfile.BadZipFile,RuntimeError,csv.Error):return
 raise AssertionError('unexpected admission')
def fixture_files():
 return {D.CERT:C,'certifi/__init__.py':b'# synthetic; never imported\n',D.DIST+'METADATA':b'Name: certifi\nVersion: 2026.10.19\n',D.DIST+'WHEEL':b'Root-Is-Purelib: true\nTag: py3-none-any\n'}
def record(files):
 buf=io.StringIO(newline='');w=csv.writer(buf)
 for n,b in sorted(files.items()):w.writerow((n,D.record_hash(b),len(b)))
 w.writerow((R,'',''));return buf.getvalue().encode()
def archive(files,extra=None):
 out=io.BytesIO()
 with warnings.catch_warnings(),zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
  warnings.simplefilter('ignore',UserWarning)
  for n,b in files.items():z.writestr(n,b)
  if extra is not None:z.writestr(*extra)
 return out.getvalue()
def admit(raw):return D.wheel_members(raw,D.digest(raw),D.digest(C),len(C))
def main(report):
 rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 f=fixture_files();f[R]=record(f);raw=archive(f);assert admit(raw)==5
 refused(lambda:D.wheel_members(raw,D.WHEEL_SHA,D.SOURCE_SHA,D.SOURCE_SIZE))
 ok('synthetic internally consistent wheel grammar passes helper only; published wheel pin refuses synthetic bytes')
 refused(lambda:D.wheel_members(raw,'0'*64,D.digest(C),len(C)))
 refused(lambda:admit(raw[:-4]))
 refused(lambda:admit(archive(f,(D.CERT,C))))
 refused(lambda:admit(archive(f,('../bad',b'x'))))
 refused(lambda:admit(archive(f,('/bad',b'x'))))
 refused(lambda:admit(archive(f,('certifi/../bad',b'x'))))
 sym=zipfile.ZipInfo('certifi/link');sym.create_system=3;sym.external_attr=(stat.S_IFLNK|0o777)<<16
 refused(lambda:admit(archive(f,(sym,b'cacert.pem'))))
 ok('archive hash mismatch, truncation, duplicate, path traversal, absolute path and symbolic link refused')
 a=dict(f);a[D.CERT]=C+b'x';refused(lambda:admit(archive(a)))
 a=dict(f);a[R]=a[R].replace(b',,\r\n',b',sha256=bad,1\r\n');refused(lambda:admit(archive(a)))
 a=dict(f);a['certifi/unlisted']=b'x';refused(lambda:admit(archive(a)))
 a=dict(f);a.pop(D.CERT);refused(lambda:admit(archive(a)))
 a=fixture_files();a[D.CERT]=C+b'x';a[R]=record(a);refused(lambda:admit(archive(a)))
 ok('unhashed, missing, unlisted, altered or internally rehashed wrong CA member refused')
 a=fixture_files();a[D.DIST+'METADATA']=b'Name: wrong\nVersion: 2026.10.19\n';a[R]=record(a);refused(lambda:admit(archive(a)))
 a=fixture_files();a[D.DIST+'WHEEL']=b'Root-Is-Purelib: false\nTag: py3-none-any\n';a[R]=record(a);refused(lambda:admit(archive(a)))
 a=fixture_files();a['certifi/big']=b'x'*D.CAP;a[R]=record(a);refused(lambda:admit(archive(a)))
 a=fixture_files();a.update({f'certifi/x{i}':b'x' for i in range(64)});a[R]=record(a);refused(lambda:admit(archive(a)))
 a=fixture_files();a['outside/file']=b'x';a[R]=record(a);refused(lambda:admit(archive(a)))
 ok('wrong distribution metadata, wheel tags, expansion bound, count bound and unrelated root refused')
 with tempfile.TemporaryDirectory() as t:
  t=pathlib.Path(t);p=t/'candidate.whl';p.write_bytes(raw)
  refused(lambda:D.wheel(p));refused(lambda:D.source(p))
  link=t/'link';link.symlink_to(p);refused(lambda:D.read_regular(link,D.CAP))
  fifo=t/'fifo';os.mkfifo(fifo);refused(lambda:D.read_regular(fifo,D.CAP))
  z=t/'empty';z.touch();refused(lambda:D.read_regular(z,D.CAP))
  z.write_bytes(b'x'*(D.CAP+1));refused(lambda:D.read_regular(z,D.CAP))
  q=sp.run([sys.executable,'-B',str(D.ROOT/'r28bm/dependency_review.py'),'wheel',str(p),'--require-external'],capture_output=True,timeout=8)
  assert q.returncode==1 and not q.stdout and q.stderr
  ok('CLI synthetic wheel refused, source mismatch and unsafe file types or bounds rejected')
 fresh=D.installed();frozen=json.loads((D.ROOT/'r28bm/installed-observation.json').read_bytes())
 assert fresh==frozen
 old=json.loads((D.ROOT/'r28ac/recheck.json').read_bytes())['dependency']['certifi']
 for k in ('record_sha256','record_bytes','installed_sha256','installed_bytes','record_matches','is_symlink'):
  assert fresh[k]==old[k]
 assert fresh['same_system_bundle_inode'] and fresh['same_system_bundle_bytes'] and fresh['record_matches_upstream'] and not fresh['record_matches']
 ok('current installed certifi observation exactly reproduces historical mismatch and same system bundle')
 p=sp.run([sys.executable,'-B',str(D.ROOT/'r28bm/dependency_review.py'),'installed','--require-external'],capture_output=True,timeout=8)
 assert p.returncode==3 and not p.stderr and json.loads(p.stdout)==fresh
 s=json.loads((D.ROOT/'r28bm/source-observation.json').read_bytes())
 assert s['source_sha256']==D.SOURCE_SHA and s['source_bytes']==D.SOURCE_SIZE and s['matches_historical_record']
 assert not s['independent_wheel_verified'] and not s['installation_authorization_verified'] and not s['gate_promoted']
 ok('recorded upstream match and live installed strict exit three; independent wheel and authorization remain unverified')
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
