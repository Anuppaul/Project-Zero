"""Model-neutral *host adapter*: framing, native process calls and explicit publication.
No instruction generation, expansion, linking, patching or execution of input artifacts here.
"""
import argparse,base64,binascii,contextvars,functools,hashlib,json,os,re,secrets,stat,struct,subprocess,sys
from pathlib import Path
from transport import frame
import host_gate
PARENT=None;ANCHOR=None
LEASE=contextvars.ContextVar("active_author_lease",default=None)
CORE='core';SDK='sdk'
def configure(parent,anchor,control,dispatcher=None):
 global PARENT,ANCHOR
 host_gate.configure(control,dispatcher)
 PARENT=Path(parent).absolute();ANCHOR=Path(anchor).absolute()
 for path in (PARENT,ANCHOR):
  fd=host_gate.directory(path);os.close(fd)
CATALOG_PIN='b16fd3b7f97382f1c3526149be993acad084291d0792987bc1e5f52513b9243c'
CURRENT_PIN='361f0ef9624cdeac97b35eef6df4919ed94fc7bdc7ccb7c42655dec5eae8d105'
VERSIONS={1:(CATALOG_PIN,'r26b.pzc',15883),2:(CURRENT_PIN,'catalog.pzc',17374)}
def version_info(version):
 if type(version) is not int or version not in VERSIONS:raise Refusal('input','unsupported author version')
 return VERSIONS[version]
MAX=1048576; SDK_MAX=0x204000-1; PATCH_MAX=2101336
def sha(data):return hashlib.sha256(data).hexdigest()
def b64(data):return base64.b64encode(data).decode('ascii')
def digest(s):return type(s) is str and re.fullmatch('[0-9a-f]{64}',s) is not None
class Refusal(Exception):
 def __init__(self,phase,message,native_exit=None,report=None):
  self.info=dict(ok=False,phase=phase,error=message,native_exit=native_exit,executed=False)
  if report is not None:self.info['inspection']=report
def transaction(fn):
 @functools.wraps(fn)
 def wrapped(*args,**kwargs):
  if LEASE.get() is not None:raise Refusal('authority','nested transaction not supported')
  try:
   with host_gate.lease(PARENT,ANCHOR) as authority:
    token=LEASE.set(authority)
    try:
     result=fn(*args,**kwargs)
     snapshot=authority[2];state=snapshot[:216]
     result['authority_state_sha256']=sha(state)
     result['authority_generation']=struct.unpack_from('<Q',state,8)[0]
     result['authority_snapshot_sha256']=sha(snapshot)
     result['authority_keyring_generation']=struct.unpack_from('<Q',snapshot,224)[0]
     result['authority_anchor_sequence']=struct.unpack_from('<Q',snapshot,528)[0]
     result['control_manifest_sha256']=host_gate.MANIFEST_PIN
     result['dispatcher_sha256']=host_gate.PIN
     return result
    finally:LEASE.reset(token)
  except (OSError,host_gate.GateError,subprocess.TimeoutExpired):raise Refusal('authority','active transaction unavailable or contended') from None
 return wrapped
def active_run(cmd,data=b'',out=None):
 authority=LEASE.get()
 if authority is None:raise Refusal('authority','active transaction required')
 return host_gate.run(authority[0],authority[1],cmd,data,out)
def unpack64(value,limit):
 if type(value) is not str or len(value)>4*((limit+2)//3):raise Refusal('input','base64 size/type')
 try:b=base64.b64decode(value,validate=True)
 except (ValueError,binascii.Error):raise Refusal('input','invalid base64') from None
 if len(b)>limit or b64(b)!=value:raise Refusal('input','noncanonical or oversized base64')
 return b
def inspect_report(data):
 if len(data)!=80 or data[:8]!=b'PZINSP01':return None
 status,profile,size,entry,count,index=struct.unpack_from('<6I',data,8)
 seg=[dict(zip(('offset','file_size','memory_size','flags'),struct.unpack_from('<4I',data,32+16*i))) for i in range(3)]
 return dict(status=status,profile=profile,size=size,entry_offset=entry,evidence_count=count,failure_index=index,segments=seg)
def native(tool,args,data,phase):
 # Optional host transport delegates tool selection and sealed execution to native gate.
 try:
  if tool==SDK and args==[CATALOG_PIN]:cmd='build-v1';out=None
  elif tool==SDK and args==[CURRENT_PIN]:cmd='build-v2';out=None
  elif tool==CORE and args in (['inspect'],['patch']):cmd=args[0];out=None
  else:raise Refusal(phase,'unsupported native selector')
  p=active_run(cmd,data,out)
 except subprocess.TimeoutExpired:raise Refusal(phase,'native deadline exceeded') from None
 except (OSError,host_gate.GateError):raise Refusal(phase,'native gate unavailable or refused') from None
 if p.returncode or p.stderr:
  raise Refusal(phase,'native tool refused',p.returncode,inspect_report(p.stdout) if phase.endswith('inspect') else None)
 return p.stdout
def strict(data,phase='inspect'):
 if not 1<=len(data)<=MAX:raise Refusal(phase,'ELF size bound')
 report=inspect_report(native(CORE,['inspect'],data,phase))
 if report is None or report['status'] or report['size']!=len(data):raise Refusal(phase,'unexpected native report')
 return report
def info(data,report,phase):
 return dict(ok=True,phase=phase,sha256=sha(data),size=len(data),inspection=report,image_b64=b64(data),executed=False,saved=False)
SPEC_PINS={'core.md': (2460, 'f760b389d255622264e2a721bd03529808c6a41e86c0480259184499c487dfb8'), 'r23a-ABI.md': (5208, 'a6d8470ee5a4c30d67828ff109f72732655827958562c32b66dae7eaf03b75ef'), 'r26a.md': (3806, 'cdc08fff7f943ac8a6cc986e95c465bee886d69cd898d10b0d58e0211de30ef2'), 'r26b.md': (3567, 'ceeee5be05ce24d9026f548f09646666958697e4da2a50f393734299d848b20e'), 'r26d.md': (1361, 'f6eabe6b1787b74bf59d75b702336a999a78a79b6de2c5c023577586ef093f4f'), 'r26e.md': (2385, 'b794a575645f2cf2f30e85126268b61b0c0d01ef7df05df63e617cb523c65c1b'), 'r26f.md': (4062, '2903a6baf565aea1241b322ae5f80a1de90ef01a2d34d11b1d3ce3b22f85c40a'), 'r26g.md': (1281, 'eb214aeb6b985b9bd3c7e4b468d60b3c16e9f0f02087353b75573a8acc0d3aa7')}
def native_data(cmd,phase='contract',out=None):
 try:p=active_run(cmd,b'',out)
 except (OSError,host_gate.GateError,subprocess.TimeoutExpired):raise Refusal(phase,'active gate unavailable or refused') from None
 if p.returncode or p.stderr:raise Refusal(phase,'active gate refused',p.returncode)
 return p.stdout
def read_specs(version):
 names=['core.md','r23a-ABI.md','r26a.md','r26b.md']
 if version==2:names+=['r26d.md','r26e.md','r26f.md','r26g.md']
 docs={}
 for name in names:
  size,pin=SPEC_PINS[name];b=native_data('abi-'+name)
  if len(b)!=size or sha(b)!=pin:raise Refusal('contract','ABI digest mismatch')
  docs[name]={'sha256':pin,'text':b.decode('utf-8')}
 return docs
@transaction
def contract(version=1):
 # Exact catalog snapshot from independently authenticated native active release.
 pin,catalog_name,size=version_info(version)
 data=native_data('catalog-v'+str(version))
 if len(data)!=size or sha(data)!=pin:raise Refusal('contract','catalog digest mismatch')
 signatures={1:('sha256','i32 sha256(data*,u64 length,digest32*) returns 0/-1; max 1 MiB'),
  2:('write32','i32 write32(pointer to 32 bytes) writes stdout; 0 success/1 failure'),
  3:('resolver','pointer resolve(base*,u64 size,u32 export_id,u32 ABI), null on failure; 6335-byte SDK image'),
  4:('network-sdk-v1.0-data','R data only; not executable'),5:('network-sdk-v1.1-data','R data only; not executable'),
  100:('read_some','i64 read_some(i32 fd,void* buf,u64 len)'),
  101:('write_all','i64 write_all(i32 fd,const void* buf,u64 len)'),
  102:('pread_some','i64 pread_some(i32 fd,void* buf,u64 len,i64 offset)'),
  103:('pwrite_some','i64 pwrite_some(i32 fd,const void* buf,u64 len,i64 offset)'),
  104:('monotonic_ns','i64 monotonic_ns()'),
  105:('wait_fd_until','i64 wait_fd_until(i32 fd,u32 events,i64 absolute_ns)'),
  106:('utf8_count','i64 utf8_count(const void* bytes,u64 length); strict Unicode scalar count, <=65536 bytes; -84 malformed, -22 invalid numeric input; mapped readable span required'),
  107:('rect_hit','i32 rect_hit(u64 rect,i32 x,i32 y); packed <hhHH rectangle, half-open bounds, 0/1'),
  108:('x11_fill_rect','i32 x11_fill_rect(void* out,u32 drawable,u32 gc,u64 rect); writes exact 20-byte X11 request to writable span; no submit; -22 null'),
  109:('toggle','i32 toggle(u32 state,u32 hit,u32 button); state/hit 0 or 1, left button 1 toggles on hit, other buttons unchanged; -22 invalid'),
  110:('region_acquire','i64 region_acquire(Region* r,u64 n); Region two u64 {address,length}, initialized zero; 1..1048576 RW/NX zeroed bytes, 0 or negative errno'),
  111:('region_release','i64 region_release(Region* r); idempotent zero record; clear only on successful munmap, failure retains ownership'),
  112:('fd_acquire','i64 fd_acquire(i32* slot,i32 borrowed_fd); initialize -1; duplicate CLOEXEC fd >=3, shared underlying offset; 0 or negative errno'),
  113:('fd_release','i64 fd_release(i32* slot); -1 idempotent; clear before one close, never retry or restore on error; borrowed fd untouched'),
  114:('lifecycle','i32 lifecycle(u32 state,u32 event,u32 owned_mask); state READY=0/RUNNING=1/DRAINING=2/CLOSED=3; event START=0/STOP=1/FINISH=2; mask bit0 region/bit1 fd; START READY mask0, STOP READY/RUNNING/DRAINING any valid mask, FINISH DRAINING/CLOSED mask0; -22 invalid, -16 busy')}
 entries=[]
 for i in range(struct.unpack_from('<I',data,12)[0]):
  off=24+56*i;id,v,size,align,k,_=struct.unpack_from('<6I',data,off);name,abi=signatures[id]
  entries.append(dict(id=id,name=name,abi=abi,abi_version=v,file_size=size,memory_size=size,alignment=align,section_class=k,sha256=data[off+24:off+56].hex()))
 result=dict(version=f'PZ-AUTHOR/{version}',target='linux-x86_64-elf',catalog_sha256=pin,
  catalog=f'Exact R26-G catalogs/{catalog_name}; independently pinned, never selected from request.',
  catalog_b64=b64(data),catalog_entries=entries,
  service_contract='SysV x86-64. I/O length <=65536, caller-owned stable fd/buffer and flags, nonnegative bytes or negative Linux errno. Positioned offsets nonnegative and no offset+len signed overflow, pwrite refuses O_APPEND. write_all may partially modify on error; SIGPIPE caller policy. Clock monotonic ns; wait events 1/4/5, absolute deadline <=60s ahead, zero timeout or raw revents (POLLNVAL -> EBADF). Readiness does not bound later blocking I/O.',
  encoding='All wire integers little endian, magic includes terminal NUL; SHA fields are 32 raw bytes, not hex. JSON binary fields are canonical standard base64.',
  sdk_wire={'header':'8B PZSDK01 NUL then 8 u32: target=1, catalog_size, component_count, relocation_count, entry_index, entry_offset, literal_byte_count, reserved=0',
   'body':'exact catalog bytes, component_count descriptors, relocation_count records, then concatenated ID=0 literal file bytes; no trailing bytes',
   'component':'56B: 6 u32 ID, ABI, file_size, memory_size, alignment, class; 32B raw SHA256(file bytes). ID=0 literal/ABI=0; positive ID exactly matches returned catalog descriptor.',
   'relocation':'24B: 6 u32 source_index, source_offset, target_index, target_offset, kind (1=REL32,2=ABS64), reserved=0. Initial field zero, sorted and nonoverlapping, source file-backed, target in component memory.',
   'layout':'1..32 components, 0..256 relocs, alignment power of two 1..4096, classes 0=RX,1=R,2=RW sorted and first RX. Only final RW may have BSS; file<=mem, mem>0. Entry inside file-backed RX. Total selected/literal and file/mapped extent <=1 MiB. Fixed base 0x400000, 288-byte headers, page-separated classes.',
   'exit':'1 arity/pin syntax, 2 framing/bounds, 3 I/O/hash, 4 catalog pin, 5 catalog entry, 6 selection/ABI, 7 literal digest, 8 link, 9 inspect'},
  patch_wire={'header':'8B PZPAT01 NUL then 4 u32 original_size, resulting_size, edit_count, reserved=0; SHA256(original), SHA256(result) raw 32B each',
   'body':'edit_count 16B records: 4 u32 original_offset, old_length, new_length, reserved=0; exact original bytes; concatenated literal new bytes in order; no trailing bytes',
   'bounds':'sizes 1..1 MiB, edits 1..256, increasing source offsets and disjoint old ranges, no two zero lengths, offset <= original size; no implicit relocations',
   'exit':'1 arity, 2 malformed/bounds, 3 I/O/hash, 4 before digest, 5 after digest'},
  inspect_exit='1 arity, 2 input/wrapper bounds, 3 I/O, 4 header, 5 segment, 6 entry, 7 evidence; structural only.',
  components='r26b/services.json and r26a/inventory.json',
  operations={'build':'canonical base64 complete PZSDK01 request; native selector then Core inspect',
   'validate':'canonical base64 raw ELF; native strict inspect',
   'repair':'canonical base64 complete PZPAT01 plus independently supplied before/after SHA-256; native patch and inspect both images',
   'save':'exact candidate ELF base64 and expected SHA-256; strict inspector then native receiver and exclusive mode-0600 publication'},
  specs=['r26a/ABI.md','r26b/ABI.md','r25d/ABI.md','r25c/ABI.md'],
  max_elf=MAX,max_sdk_request=SDK_MAX,max_patch_request=PATCH_MAX,
  authority='Shared control parent/root and managed parent/anchor/root leases across the complete host operation; verified native dispatcher and signed active 1.1 release required for every subcall; no candidate execution; explicit save only after review; no source conversion or inferred patch; local trusted host.',
  provider='Model-neutral data contract; no hosted provider or desktop client certification.')
 if version==2:
  result['service_contract']+=' UTF-8 numeric bounds do not authorize pointers. GUI rectangles are packed little-endian <hhHH, drawing only builds wire bytes. Resource records are stable, mapped, single-owner, nonconcurrent, outside described resources; no copying/forging/external close/unmap; ownership mask derived from actual records; no scheduler or automatic cleanup.'
  result['specs']+=['r26d/ABI.md','r26e/ABI.md','r26f/ABI.md','r26g/ABI.md']
  result['components']='R26-G abi/catalog-inventory.json, abi/services.json and abi/r26d.md through abi/r26f.md'
 result['abi_documents']=read_specs(version)
 return result
@transaction
def build(request_b64,version=1):
 pin,_,_=version_info(version)
 request=unpack64(request_b64,SDK_MAX)
 image=native(SDK,[pin],request,'build')
 return info(image,strict(image),'build')
@transaction
def validate(image_b64):
 image=unpack64(image_b64,MAX);return info(image,strict(image),'validate')
@transaction
def repair(patch_b64,before_sha256,after_sha256):
 request=unpack64(patch_b64,PATCH_MAX)
 if not digest(before_sha256) or not digest(after_sha256):raise Refusal('input','invalid expected digest')
 # Only framing and independent identity authorization here. Native patch decides validity.
 if len(request)<88 or request[24:56].hex()!=before_sha256 or request[56:88].hex()!=after_sha256:
  raise Refusal('input','patch digests do not match separately supplied expectations')
 image=native(CORE,['patch'],request,'repair')
 # Bounds have been validated by native patch; extract original for independent strict inspection.
 old_size,_,count=struct.unpack_from('<3I',request,8);start=88+16*count;old=request[start:start+old_size]
 if sha(old)!=before_sha256 or sha(image)!=after_sha256:raise Refusal('repair','unexpected native image identity')
 strict(old,'before-inspect')
 return info(image,strict(image,'after-inspect'),'repair')
def root_directory(root):
 root=Path(root).absolute()
 try:s=root.lstat()
 except OSError:raise Refusal('save','output directory unavailable') from None
 if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or stat.S_IMODE(s.st_mode)!=0o700:
  raise Refusal('save','output root must be an owned 0700 directory, not a symlink')
 return root
@transaction
def save(root,image_b64,sha256):
 image=unpack64(image_b64,MAX)
 if not digest(sha256) or sha(image)!=sha256:raise Refusal('save','candidate digest mismatch')
 report=strict(image);root=root_directory(root)
 # Descriptor-anchored output for the entire publication; no reopening
 # lexical paths between native check and receive or final link.
 manifest=dict(version='PZ-BGF/1',target='linux-x86_64-elf',size=len(image),records=['h'+image.hex()])
 outfd=None;tmpfd=None;name=None
 try:
  outfd=host_gate.directory(root)
  if native_data('check-output','save',outfd)!=b'OUTPUT_OK\n':raise Refusal('save','output authority refused')
  for _ in range(8):
   candidate='.author-'+secrets.token_hex(16)
   try:os.mkdir(candidate,0o700,dir_fd=outfd)
   except FileExistsError:continue
   name=candidate;break
  if name is None:raise Refusal('save','temporary name collision')
  tmpfd=host_gate.directory(name,dir_fd=outfd)
  p=active_run('receive',frame(manifest),tmpfd)
  if p.returncode or p.stdout or p.stderr:raise Refusal('receive','native receive refused',p.returncode)
  fd=os.open('candidate',os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=tmpfd)
  try:
   st=os.fstat(fd)
   if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.geteuid() or st.st_nlink!=1 or stat.S_IMODE(st.st_mode)!=0o600 or st.st_size!=len(image) or os.pread(fd,len(image)+1,0)!=image:raise Refusal('receive','native receiver output mismatch')
  finally:os.close(fd)
  # Reverify control plane immediately before the external exclusive publication.
  host_gate.verify_control()
  path=root/(sha256+'.elf')
  try:os.link('candidate',path.name,src_dir_fd=tmpfd,dst_dir_fd=outfd,follow_symlinks=False)
  except FileExistsError:raise Refusal('save','artifact already exists') from None
 except (OSError,host_gate.GateError,subprocess.TimeoutExpired):raise Refusal('save','publication I/O failure') from None
 finally:
  try:
   if tmpfd is not None:
    try:os.unlink('candidate',dir_fd=tmpfd)
    except FileNotFoundError:pass
    finally:os.close(tmpfd)
  finally:
   if outfd is not None:
    try:
     if name is not None:os.rmdir(name,dir_fd=outfd)
    finally:os.close(outfd)

 return dict(ok=True,phase='save',sha256=sha256,size=len(image),inspection=report,path=str(path),executed=False,saved=True)
def guarded(fn,*args):
 try:return fn(*args)
 except Refusal as e:return e.info
def main():
 p=argparse.ArgumentParser(description='Project Zero native authoring host CLI (never executes candidate)');p.add_argument('--control',required=True,type=Path);p.add_argument('--dispatcher',type=Path);p.add_argument('--parent',required=True,type=Path);p.add_argument('--anchor',required=True,type=Path);p.add_argument('--version',type=int,choices=(1,2),default=1)
 s=p.add_subparsers(dest='cmd',required=True);s.add_parser('contract')
 for name,lim in [('build',SDK_MAX),('validate',MAX),('repair',PATCH_MAX),('save',MAX)]:
  q=s.add_parser(name);q.add_argument('file',type=Path);q.set_defaults(limit=lim)
  if name=='repair':q.add_argument('--before',required=True);q.add_argument('--after',required=True)
  if name=='save':q.add_argument('--sha256',required=True);q.add_argument('--out',required=True,type=Path)
 a=p.parse_args()
 try:
  configure(a.parent,a.anchor,a.control,a.dispatcher)
  if a.cmd=='contract':result=contract(a.version)
  else:
   with a.file.open('rb') as f:raw=f.read(a.limit+1)
   if len(raw)>a.limit:raise Refusal('input','request size bound')
   b=b64(raw)
   if a.cmd=='build':result=build(b,a.version)
   elif a.cmd=='validate':result=validate(b)
   elif a.cmd=='repair':result=repair(b,a.before,a.after)
   else:result=save(a.out,b,a.sha256)
 except Refusal as e:result=e.info
 except (OSError,host_gate.GateError):result=Refusal('input','candidate or request unavailable').info
 print(json.dumps(result,indent=2))
 return 2 if result.get('ok') is False else 0
if __name__=='__main__':sys.exit(main())

