"""Read-only CA-bundle composition, aggregate evidence only; no trust changes."""
import argparse,base64,collections,hashlib,io,os,pathlib,re,stat,sys,zipfile
ROOT=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'r28bm'))
import dependency_review as D
SCHEMA='PZDBES-CA-BUNDLE-COMPOSITION-1'
CERT_BEGIN=b'-----BEGIN CERTIFICATE-----'
CERT_END=b'-----END CERTIFICATE-----'
PEM=re.compile(rb'-----BEGIN CERTIFICATE-----[ \t\r\n]+([A-Za-z0-9+/= \t\r\n]+)-----END CERTIFICATE-----')
require=D.require
MAX_SOURCE=512
def safe_rel(n):
 require(type(n) is str and len(n)<=240 and n.endswith('.crt') and not n.startswith('/') and '\\' not in n,'certificate path')
 parts=n.split('/')
 require(len(parts)<=8 and all(p not in ('','.','..') and all(c.isalnum() or c in '_.+= -' for c in p) for p in parts),'certificate path')
 return parts
def parse_config(raw):
 lines=raw.decode('utf-8').splitlines();enabled=[];disabled=[];seen=set()
 require(len(lines)<=4096,'config lines')
 for line in lines:
  if not line or line.startswith('#'):continue
  off=line.startswith('!');n=line[1:] if off else line
  safe_rel(n);require(n not in seen and len(seen)<MAX_SOURCE,'duplicate or excessive certificate config')
  seen.add(n);(disabled if off else enabled).append(n)
 return enabled,disabled
def read_cert(root,n):
 parts=safe_rel(n)
 p=root;require(stat.S_ISDIR(p.lstat().st_mode),'source root')
 for part in parts[:-1]:
  p=p/part;require(stat.S_ISDIR(p.lstat().st_mode),'source directory shape')
 return D.read_regular(p/parts[-1],65536)
def local_names(root):
 out=[];dirs=[]
 require(stat.S_ISDIR(root.lstat().st_mode),'local root')
 def visit(p,depth):
  require(depth<=8 and len(dirs)<MAX_SOURCE,'local directory bound');dirs.append(p)
  st=p.lstat();require(stat.S_ISDIR(st.st_mode),'local directory shape')
  entries=list(p.iterdir());require(len(entries)<=MAX_SOURCE,'local directory entries')
  for q in entries:
   s=q.lstat()
   if stat.S_ISDIR(s.st_mode):visit(q,depth+1)
   elif q.name.endswith('.crt'):
    require(stat.S_ISREG(s.st_mode),'local certificate file shape')
    n=q.relative_to(root).as_posix();safe_rel(n);require(len(out)<MAX_SOURCE,'local count');out.append(n)
   else:require(stat.S_ISREG(s.st_mode),'unexpected local member')
  require(D.meta(st)==D.meta(p.lstat()),'local directory changed')
 visit(root,0);return sorted(out)
def der_counts(raw):
 matches=PEM.findall(raw)
 require(0<len(matches)<=MAX_SOURCE and raw.count(CERT_BEGIN)==raw.count(CERT_END)==len(matches),'PEM framing')
 hashes=[]
 for m in matches:
  enc=re.sub(rb'[ \t\r\n]',b'',m)
  b=base64.b64decode(enc,validate=True)
  require(0<len(b)<=65536 and base64.b64encode(b)==enc,'PEM base64')
  hashes.append(hashlib.sha256(b).digest())
 return collections.Counter(hashes)
def join_certificates(sources):
 return b''.join(b if b.endswith(b'\n') else b+b'\n' for b in sources)
def composition(conf,enabled_root,local_root,system,upstream):
 config=D.read_regular(conf,65536);enabled,disabled=parse_config(config);local=local_names(local_root)
 require(enabled and len(enabled)+len(local)<=MAX_SOURCE,'source count')
 src=[read_cert(enabled_root,n) for n in enabled];loc=[read_cert(local_root,n) for n in local]
 require(all(sum(der_counts(b).values())==1 for b in src+loc),'source file certificate count')
 actual=D.read_regular(system,D.CAP);reconstructed=join_certificates(src+loc)
 require(len(reconstructed)<=D.CAP,'bundle bound')
 sc=der_counts(actual);uc=der_counts(upstream);ec=collections.Counter();lc=collections.Counter()
 for b in src:ec.update(der_counts(b))
 for b in loc:lc.update(der_counts(b))
 # Recheck exact bytes and names, not just cardinality. No per-CA data
 # is returned, written, or transmitted.
 require(D.read_regular(conf,65536)==config and local_names(local_root)==local and D.read_regular(system,D.CAP)==actual,'bundle inputs changed')
 require([read_cert(enabled_root,n) for n in enabled]==src and [read_cert(local_root,n) for n in local]==loc,'certificate inputs changed')
 return dict(enabled_config_entries=len(enabled),disabled_config_entries=len(disabled),local_certificate_files=len(local),system_certificates=sum(sc.values()),system_unique_certificates=len(sc),
  upstream_certificates=sum(uc.values()),upstream_unique_certificates=len(uc),system_only_certificates=sum((sc-uc).values()),upstream_only_certificates=sum((uc-sc).values()),
  enabled_certificate_count=sum(ec.values()),local_certificate_count=sum(lc.values()),system_local_overlap=sum((sc&lc).values()),
  source_missing_from_system=sum((ec+lc-sc).values()),system_extra_vs_sources=sum((sc-(ec+lc)).values()),
  certificate_multiset_matches_sources=sc==ec+lc,exact_reconstruction_matches_system=reconstructed==actual,
  system_bytes=len(actual),system_sha256=D.digest(actual),reconstructed_bytes=len(reconstructed),reconstructed_sha256=D.digest(reconstructed))
def run(wheel):
 raw=D.read_regular(wheel,D.CAP);D.wheel_members(raw,D.WHEEL_SHA,D.SOURCE_SHA,D.SOURCE_SIZE)
 with zipfile.ZipFile(io.BytesIO(raw)) as z:up=z.read(D.CERT)
 installed=D.installed()
 require(installed['is_symlink'] and installed['same_system_bundle_inode'] and installed['same_system_bundle_bytes'] and installed['record_matches_upstream'] and not installed['record_matches'],'managed CA substitution shape changed')
 o=composition(pathlib.Path('/etc/ca-certificates.conf'),pathlib.Path('/usr/share/ca-certificates'),pathlib.Path('/usr/local/share/ca-certificates'),pathlib.Path('/etc/ssl/certs/ca-certificates.crt'),up)
 require(o['system_sha256']==installed['installed_sha256'] and o['system_bytes']==installed['installed_bytes'],'system bundle changed')
 return dict(schema=SCHEMA,scope='CURRENT_HOST_AGGREGATE_CA_COMPOSITION',**o,upstream_wheel_sha256=D.WHEEL_SHA,upstream_ca_sha256=D.SOURCE_SHA,installed_certifi_uses_system_bundle=True,
  certificate_der_body_multiset_only=True,certificate_validity_or_trust_policy_verified=False,
  installation_authorization_verified=False,dependency_gate='BLOCKED',gate_promoted=False,production='NOT_ACCEPTED',project_complete=False)
def main():
 p=argparse.ArgumentParser();p.add_argument('wheel',type=pathlib.Path);p.add_argument('--require-external',action='store_true');a=p.parse_args()
 try:
  sys.stdout.buffer.write(D.pretty(run(a.wheel)));return 3 if a.require_external else 0
 except Exception:
  print('CA composition refused: verify the exact wheel, local source shape and stable bundle inputs.',file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
