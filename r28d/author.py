"""Model-neutral *host adapter*: framing, native process calls and explicit publication.
No instruction generation, expansion, linking, patching or execution of input artifacts here.
"""
import argparse,base64,binascii,hashlib,json,os,re,stat,struct,subprocess,sys,tempfile
from pathlib import Path
from transport import frame
import host_gate
ROOT=None
CORE='core';SDK='sdk'
def configure(root):
 global ROOT
 ROOT=Path(root).absolute()
 fd=host_gate.directory(ROOT);os.close(fd)
CATALOG_PIN='b16fd3b7f97382f1c3526149be993acad084291d0792987bc1e5f52513b9243c'
MAX=1048576; SDK_MAX=0x204000-1; PATCH_MAX=2101336
def sha(data):return hashlib.sha256(data).hexdigest()
def b64(data):return base64.b64encode(data).decode('ascii')
def digest(s):return type(s) is str and re.fullmatch('[0-9a-f]{64}',s) is not None
class Refusal(Exception):
 def __init__(self,phase,message,native_exit=None,report=None):
  self.info=dict(ok=False,phase=phase,error=message,native_exit=native_exit,executed=False)
  if report is not None:self.info['inspection']=report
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
  if tool==SDK and args==[CATALOG_PIN]:cmd='build';out=None
  elif tool==CORE and args in (['inspect'],['patch']):cmd=args[0];out=None
  elif tool==CORE and len(args)==2 and args[0]=='receive' and Path(args[1]).name=='candidate':cmd='receive';out=Path(args[1]).parent
  else:raise Refusal(phase,'unsupported native selector')
  p=host_gate.run(ROOT,cmd,data,out)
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
def contract():
 # Deliver exact fixed catalog bytes and descriptor metadata to clients without repository access.
 try:
  fd=os.open(ROOT/'r26b/fixtures/services.pzc',os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
  try:
   st=os.fstat(fd)
   if not stat.S_ISREG(st.st_mode) or st.st_size!=15883:raise Refusal('contract','catalog metadata mismatch')
   data=os.pread(fd,15884,0)
  finally:os.close(fd)
 except OSError:raise Refusal('contract','catalog unavailable') from None
 if sha(data)!=CATALOG_PIN:raise Refusal('contract','catalog digest mismatch')
 signatures={1:('sha256','i32 sha256(data*,u64 length,digest32*) returns 0/-1; max 1 MiB'),
  2:('write32','i32 write32(pointer to 32 bytes) writes stdout; 0 success/1 failure'),
  3:('resolver','pointer resolve(base*,u64 size,u32 export_id,u32 ABI), null on failure; 6335-byte SDK image'),
  4:('network-sdk-v1.0-data','R data only; not executable'),5:('network-sdk-v1.1-data','R data only; not executable'),
  100:('read_some','i64 read_some(i32 fd,void* buf,u64 len)'),
  101:('write_all','i64 write_all(i32 fd,const void* buf,u64 len)'),
  102:('pread_some','i64 pread_some(i32 fd,void* buf,u64 len,i64 offset)'),
  103:('pwrite_some','i64 pwrite_some(i32 fd,const void* buf,u64 len,i64 offset)'),
  104:('monotonic_ns','i64 monotonic_ns()'),
  105:('wait_fd_until','i64 wait_fd_until(i32 fd,u32 events,i64 absolute_ns)')}
 entries=[]
 for i in range(struct.unpack_from('<I',data,12)[0]):
  off=24+56*i;id,v,size,align,k,_=struct.unpack_from('<6I',data,off);name,abi=signatures[id]
  entries.append(dict(id=id,name=name,abi=abi,abi_version=v,file_size=size,memory_size=size,alignment=align,section_class=k,sha256=data[off+24:off+56].hex()))
 return dict(version='PZ-AUTHOR/1',target='linux-x86_64-elf',catalog_sha256=CATALOG_PIN,
  catalog='Exact r26b/fixtures/services.pzc, IDs 1-5 and 100-105; independently pinned, never selected from request.',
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
  authority='No candidate execution; explicit save only after review; no source conversion or inferred patch; local trusted host.',
  provider='Model-neutral data contract; no hosted provider or desktop client certification.')
def build(request_b64):
 request=unpack64(request_b64,SDK_MAX)
 image=native(SDK,[CATALOG_PIN],request,'build')
 return info(image,strict(image),'build')
def validate(image_b64):
 image=unpack64(image_b64,MAX);return info(image,strict(image),'validate')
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
 try:root.mkdir(mode=0o700,parents=True,exist_ok=True);s=root.lstat()
 except OSError:raise Refusal('save','output directory unavailable') from None
 if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or stat.S_IMODE(s.st_mode)!=0o700:
  raise Refusal('save','output root must be an owned 0700 directory, not a symlink')
 return root
def save(root,image_b64,sha256):
 image=unpack64(image_b64,MAX)
 if not digest(sha256) or sha(image)!=sha256:raise Refusal('save','candidate digest mismatch')
 report=strict(image);root=root_directory(root)
 # Frame exact literal bytes, no instruction selection; native Core receiver performs expansion and writing.
 manifest=dict(version='PZ-BGF/1',target='linux-x86_64-elf',size=len(image),records=['h'+image.hex()])
 try:
  with tempfile.TemporaryDirectory(prefix='.author-',dir=root) as td:
   tmp=Path(td)/'candidate';out=native(CORE,['receive',tmp],frame(manifest),'receive')
   s=tmp.lstat()
   if out or not stat.S_ISREG(s.st_mode) or stat.S_IMODE(s.st_mode)!=0o600 or s.st_size!=len(image) or tmp.read_bytes()!=image:
    raise Refusal('receive','native receiver output mismatch')
   path=root/(sha256+'.elf')
   try:os.link(tmp,path,follow_symlinks=False)
   except FileExistsError:raise Refusal('save','artifact already exists') from None
 except OSError:raise Refusal('save','publication I/O failure') from None
 return dict(ok=True,phase='save',sha256=sha256,size=len(image),inspection=report,path=str(path),executed=False,saved=True)
def guarded(fn,*args):
 try:return fn(*args)
 except Refusal as e:return e.info
def main():
 p=argparse.ArgumentParser(description='Project Zero native authoring host CLI (never executes candidate)');p.add_argument('--candidate',required=True,type=Path)
 s=p.add_subparsers(dest='cmd',required=True);s.add_parser('contract')
 for name,lim in [('build',SDK_MAX),('validate',MAX),('repair',PATCH_MAX),('save',MAX)]:
  q=s.add_parser(name);q.add_argument('file',type=Path);q.set_defaults(limit=lim)
  if name=='repair':q.add_argument('--before',required=True);q.add_argument('--after',required=True)
  if name=='save':q.add_argument('--sha256',required=True);q.add_argument('--out',required=True,type=Path)
 a=p.parse_args()
 try:
  configure(a.candidate)
  if a.cmd=='contract':result=contract()
  else:
   with a.file.open('rb') as f:raw=f.read(a.limit+1)
   if len(raw)>a.limit:raise Refusal('input','request size bound')
   b=b64(raw)
   if a.cmd=='build':result=build(b)
   elif a.cmd=='validate':result=validate(b)
   elif a.cmd=='repair':result=repair(b,a.before,a.after)
   else:result=save(a.out,b,a.sha256)
 except Refusal as e:result=e.info
 except (OSError,host_gate.GateError):result=Refusal('input','candidate or request unavailable').info
 print(json.dumps(result,indent=2))
 return 2 if result.get('ok') is False else 0
if __name__=='__main__':sys.exit(main())
