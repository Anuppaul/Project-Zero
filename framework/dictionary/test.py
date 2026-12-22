import asyncio,json,sys
from pathlib import Path
from zero import Dictionary,ROOT,bridge,learn,collect,read,digest
here=Path(__file__).resolve().parent
lock=json.loads((here/'sources.json').read_text())
doc=json.loads((here/'dictionary.json').read_text())
assert learn(collect(lock[::-1]+lock))==doc
d=Dictionary(doc)
b=read(ROOT/'pz3/pz3')
m=d.encode(b)
assert d.lookup()['total']==len(doc['entries']) and d.lookup(offset=16)['matches']['d16']==doc['entries'][16]
assert all(x.startswith('ff') for x in d.lookup('ff')['matches'].values())
assert bridge.expand(d.translate(m))==b
for fields in [dict(dictionary='bad'),dict(size=10),dict(records=['d256']),dict(records=['d01']),
               dict(records=['c1,1']),dict(records=['z9999999']),dict(target='other'),dict(records=['d0']*8193)]:
    try:bridge.validate(d.translate(m|fields))
    except ValueError:continue
    raise AssertionError(fields)
print('PASS deterministic rebuild, lookup, held-out round trip, eight rejection cases')
async def smoke():
    from mcp import ClientSession,StdioServerParameters
    from mcp.client.stdio import stdio_client
    params=StdioServerParameters(command=sys.executable,args=[str(here/'zero.py'),'stdio'])
    async with stdio_client(params) as (r,w),ClientSession(r,w) as client:
        await client.initialize()
        for name,args,expected in [('zero_contract',{},d.id),('zero_lookup',{'prefix':'0067'},'d0'),('zero_validate',{'manifest':m},digest(b))]:
            result=await client.call_tool(name,args)
            assert not result.isError and expected in str(result.content)
            print('PASS MCP',name)
if '--mcp' in sys.argv:asyncio.run(smoke())
