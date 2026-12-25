"""Actual MCP SDK stdio client; no external model API or automatic execution."""
import asyncio,json,sys
from pathlib import Path
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
ROOT=Path(__file__).resolve().parent
def params(out):
 return StdioServerParameters(command=sys.executable,args=[str(ROOT/'server.py'),'--out',str(out)])
def result(r):
 if r.isError:raise ValueError(r.content[0].text)
 if r.structuredContent is not None:return r.structuredContent
 return json.loads(r.content[0].text)
async def main(out,manifest,save):
 async with stdio_client(params(out)) as (read,write):
  async with ClientSession(read,write) as s:
   await s.initialize()
   result(await s.call_tool('pz_contract'))
   info=result(await s.call_tool('pz_validate',{'manifest':manifest}))
   if save:info=result(await s.call_tool('pz_save',{'manifest':manifest,'sha256':info['sha256']}))
   print(json.dumps(info,indent=2))
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('manifest',type=Path);p.add_argument('--save',action='store_true');a=p.parse_args()
 asyncio.run(main(a.out,json.loads(a.manifest.read_text()),a.save))
