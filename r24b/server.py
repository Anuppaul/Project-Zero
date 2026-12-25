"""MCP host adapter only: no byte expansion, opcode selection or execution."""
import argparse, hashlib, os, re, stat, subprocess, sys, tempfile
from pathlib import Path
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'r24a'))
from transport import frame
sys.path.insert(0,str(BASE/'framework'))
from bridge import contract
DECODER=BASE/'r24a/pz-decode'
DECODER_SHA='0e7a34b1aa907893e64c85e57e0e1ab1960949c92a2cd18bd4720c670c716e9c'
def trusted_root(path):
 path=Path(path).absolute()
 path.mkdir(mode=0o700,parents=True,exist_ok=True)
 s=path.lstat()
 if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or stat.S_IMODE(s.st_mode)!=0o700:
  raise ValueError('output root must be an owned 0700 directory, not a symlink')
 return path
def decoded(manifest,path):
 wire=frame(manifest)
 try:r=subprocess.run([DECODER,path],input=wire,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10,check=False)
 except subprocess.TimeoutExpired:raise ValueError('native decoder deadline exceeded') from None
 if r.returncode or r.stdout or r.stderr:raise ValueError(f'native receiver refused ({r.returncode})')
 s=path.lstat()
 if not stat.S_ISREG(s.st_mode) or stat.S_IMODE(s.st_mode)!=0o600 or s.st_size!=manifest['size']:
  raise ValueError('unexpected native output metadata')
 data=path.read_bytes()
 return dict(sha256=hashlib.sha256(data).hexdigest(),size=len(data),status='basic ELF checks passed',executed=False)
def server(root):
 if hashlib.sha256(DECODER.read_bytes()).hexdigest()!=DECODER_SHA:raise ValueError('native receiver digest mismatch')
 root=trusted_root(root)
 m=FastMCP('Project Zero native authoring',instructions='Call pz_contract; supply exact machine bytes; validate first; save only when user explicitly requests. Never execute through this server.',log_level='WARNING')
 read=ToolAnnotations(readOnlyHint=True,openWorldHint=False)
 @m.tool(annotations=read)
 def pz_contract()->dict:
  """Get exact PZ-BGF/1 native authoring contract."""
  d=contract();d['receiver']='R24-A native pz-decode';return d
 @m.tool(annotations=read)
 def pz_validate(manifest:dict)->dict:
  """Validate exact bytes through native receiver in a temporary directory."""
  with tempfile.TemporaryDirectory(prefix='.validate-',dir=root) as d:
   return decoded(manifest,Path(d)/'candidate')
 @m.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False,openWorldHint=False))
 def pz_save(manifest:dict,sha256:str)->dict:
  """Explicitly save a digest-validated non-executable artifact; no replacement."""
  if not re.fullmatch('[0-9a-f]{64}',sha256):raise ValueError('invalid digest')
  with tempfile.TemporaryDirectory(prefix='.save-',dir=root) as d:
   tmp=Path(d)/'candidate';result=decoded(manifest,tmp)
   if result['sha256']!=sha256:raise ValueError('digest mismatch')
   path=root/(sha256+'.elf')
   try:os.link(tmp,path,follow_symlinks=False)
   except FileExistsError:raise ValueError('artifact already exists') from None
   return dict(result,path=str(path))
 return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 server(a.out).run(transport='stdio')
