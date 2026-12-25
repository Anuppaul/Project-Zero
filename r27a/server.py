"""Compatibility host adapter, extends the unchanged R24-B MCP stdio server."""
import argparse,importlib.util
from pathlib import Path
from mcp.types import ToolAnnotations
import author
spec=importlib.util.spec_from_file_location('r24b_legacy_server',author.ROOT/'r24b/server.py')
legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
def server(root):
 root=author.root_directory(root)
 m=legacy.server(root)
 read=ToolAnnotations(readOnlyHint=True,openWorldHint=False)
 @m.tool(annotations=read)
 def pz_author_contract()->dict:
  """Model-neutral explicit native authoring contract (PZ-AUTHOR/1)."""
  return author.contract()
 @m.tool(annotations=read)
 def pz_author_build(request_b64:str)->dict:
  """Build a complete explicit PZSDK01 request against the fixed trusted catalog; never execute."""
  return author.guarded(author.build,request_b64)
 @m.tool(annotations=read)
 def pz_author_validate(image_b64:str)->dict:
  """Strict native structural inspection of candidate, not code safety."""
  return author.guarded(author.validate,image_b64)
 @m.tool(annotations=read)
 def pz_author_repair(patch_b64:str,before_sha256:str,after_sha256:str)->dict:
  """Apply explicit digest-bound native patch and inspect both images; never save/execute."""
  return author.guarded(author.repair,patch_b64,before_sha256,after_sha256)
 @m.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False,openWorldHint=False))
 def pz_author_save(image_b64:str,sha256:str)->dict:
  """Explicitly save exact strictly inspected digest-confirmed artifact without replacement or execute permission."""
  return author.guarded(author.save,root,image_b64,sha256)
 return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();server(a.out).run(transport='stdio')
