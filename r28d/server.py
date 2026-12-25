"""Optional MCP transport; both generations use native sealed tool gateway."""
import argparse,hashlib,os,re,stat,subprocess,tempfile
from pathlib import Path
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
import author,host_gate
from transport import frame
from legacy_contract import contract
def decoded(manifest,path):
 wire=frame(manifest)
 try:r=host_gate.run(author.ROOT,'decode',wire,path.parent,timeout=10)
 except (subprocess.TimeoutExpired,OSError,host_gate.GateError) as e:raise ValueError('native receiver gate unavailable or refused') from e
 if r.returncode or r.stdout or r.stderr:raise ValueError(f'native receiver refused ({r.returncode})')
 s=path.lstat()
 if not stat.S_ISREG(s.st_mode) or stat.S_IMODE(s.st_mode)!=0o600 or s.st_size!=manifest['size']:raise ValueError('unexpected native output metadata')
 b=path.read_bytes()
 return dict(sha256=hashlib.sha256(b).hexdigest(),size=len(b),status='basic ELF checks passed',executed=False)
def server(candidate,root):
 author.configure(candidate);root=author.root_directory(root)
 m=FastMCP('Project Zero native authoring',instructions='Call pz_author_contract or pz_contract first. Validate exact native bytes. Save only on explicit request. Never execute candidate.',log_level='WARNING')
 read=ToolAnnotations(readOnlyHint=True,openWorldHint=False)
 write=ToolAnnotations(readOnlyHint=False,destructiveHint=False,openWorldHint=False)
 @m.tool(annotations=read)
 def pz_contract()->dict:
  """Get exact PZ-BGF/1 native authoring contract."""
  d=contract();d['receiver']='R24-A native pz-decode';return d
 @m.tool(annotations=read)
 def pz_validate(manifest:dict)->dict:
  """Validate through sealed pinned native receiver; structural, not safety."""
  with tempfile.TemporaryDirectory(prefix='.validate-',dir=root) as d:return decoded(manifest,Path(d)/'candidate')
 @m.tool(annotations=write)
 def pz_save(manifest:dict,sha256:str)->dict:
  """Explicit non-executable no-replace save after digest check."""
  if not re.fullmatch('[0-9a-f]{64}',sha256):raise ValueError('invalid digest')
  with tempfile.TemporaryDirectory(prefix='.save-',dir=root) as d:
   tmp=Path(d)/'candidate';result=decoded(manifest,tmp)
   if result['sha256']!=sha256:raise ValueError('digest mismatch')
   path=root/(sha256+'.elf')
   try:os.link(tmp,path,follow_symlinks=False)
   except FileExistsError:raise ValueError('artifact already exists') from None
   return dict(result,path=str(path))
 @m.tool(annotations=read)
 def pz_author_contract()->dict:
  """Explicit PZ-AUTHOR/1 contract."""
  return author.contract()
 @m.tool(annotations=read)
 def pz_author_build(request_b64:str)->dict:
  """Native build against fixed catalog; never execute output."""
  return author.guarded(author.build,request_b64)
 @m.tool(annotations=read)
 def pz_author_validate(image_b64:str)->dict:
  """Native structural inspection, not safety certification."""
  return author.guarded(author.validate,image_b64)
 @m.tool(annotations=read)
 def pz_author_repair(patch_b64:str,before_sha256:str,after_sha256:str)->dict:
  """Explicit native patch, verify both images."""
  return author.guarded(author.repair,patch_b64,before_sha256,after_sha256)
 @m.tool(annotations=write)
 def pz_author_save(image_b64:str,sha256:str)->dict:
  """Explicit no-replace non-executable save."""
  return author.guarded(author.save,root,image_b64,sha256)
 return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--candidate',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();server(a.candidate,a.out).run(transport='stdio')
