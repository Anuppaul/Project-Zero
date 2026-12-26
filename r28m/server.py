"""Optional local MCP stdio host. All native operations use sealed gateway."""
import argparse
from pathlib import Path
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
import author

def server(parent,anchor,out,control,dispatcher=None):
 author.configure(parent,anchor,control,dispatcher);root=author.root_directory(out)
 m=FastMCP('Project Zero versioned native authoring',instructions='Select pz_author_contract (v1) or pz_author_v2_contract (v2) first. Use corresponding build. Review exact bytes; save only explicitly. Never execute candidates.',log_level='WARNING')
 read=ToolAnnotations(readOnlyHint=True,openWorldHint=False)
 write=ToolAnnotations(readOnlyHint=False,destructiveHint=False,openWorldHint=False)
 @m.tool(annotations=read)
 def pz_author_contract()->dict:
  """Get the fixed PZ-AUTHOR/1 eleven-component catalog and contract."""
  return author.guarded(author.contract,1)
 @m.tool(annotations=read)
 def pz_author_build(request_b64:str)->dict:
  """Build exact v1 native request; no execution or save."""
  return author.guarded(author.build,request_b64,1)
 @m.tool(annotations=read)
 def pz_author_validate(image_b64:str)->dict:
  """Native strict structural inspection, not safety certification."""
  return author.guarded(author.validate,image_b64)
 @m.tool(annotations=read)
 def pz_author_repair(patch_b64:str,before_sha256:str,after_sha256:str)->dict:
  """Native explicit patch with independent before/after hashes."""
  return author.guarded(author.repair,patch_b64,before_sha256,after_sha256)
 @m.tool(annotations=write)
 def pz_author_save(image_b64:str,sha256:str)->dict:
  """Explicit exclusive non-executable publication."""
  return author.guarded(author.save,root,image_b64,sha256)
 @m.tool(annotations=read)
 def pz_author_v2_contract()->dict:
  """Get PZ-AUTHOR/2 twenty-component catalog and contract."""
  return author.guarded(author.contract,2)
 @m.tool(annotations=read)
 def pz_author_v2_build(request_b64:str)->dict:
  """Build exact v2 native request, never execute or save."""
  return author.guarded(author.build,request_b64,2)
 @m.tool(annotations=read)
 def pz_author_v2_validate(image_b64:str)->dict:
  """Native strict structural inspection, version-independent ELF."""
  return author.guarded(author.validate,image_b64)
 @m.tool(annotations=read)
 def pz_author_v2_repair(patch_b64:str,before_sha256:str,after_sha256:str)->dict:
  """Native explicit patch and verified identities; version-independent ELF."""
  return author.guarded(author.repair,patch_b64,before_sha256,after_sha256)
 @m.tool(annotations=write)
 def pz_author_v2_save(image_b64:str,sha256:str)->dict:
  """Explicit exclusive non-executable publication after review."""
  return author.guarded(author.save,root,image_b64,sha256)
 return m

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--control',required=True,type=Path);p.add_argument('--dispatcher',type=Path);p.add_argument('--parent',required=True,type=Path);p.add_argument('--anchor',required=True,type=Path);p.add_argument('--out',required=True,type=Path)
 a=p.parse_args();server(a.parent,a.anchor,a.out,a.control,a.dispatcher).run(transport='stdio')
