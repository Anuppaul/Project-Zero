import asyncio,json,os,subprocess,sys,tempfile
from pathlib import Path
import lab as z
os.chdir(z.ROOT)
def reject(fn,*args):
    try:fn(*args)
    except (ValueError,subprocess.CalledProcessError):return
    raise AssertionError('accepted invalid input')
todo=z.read('todo.json')
books=z.read('books.json')
pack,image=z.build(todo)
assert image==Path('todo').read_bytes()==bytes.fromhex(Path('todo.hex').read_text())
assert pack==Path('todo.pz8').read_bytes()
assert z.EXE.read_bytes()==bytes.fromhex(Path('zero-export.hex').read_text())
print('PASS direct image, exporter hex, object and byte identity')
base=z.CORE.read_bytes()
for bad in [b'',b'PZ8A0',b'PZ8A0000',b'PZ8A'+bytes(4),pack[:-1],pack+pack[4:],pack+b'A'*8192]:
    reject(z.export,base,bad)
print('PASS seven framing, bounds and overlap rejections')
for bad in [{'namespace':'../xx'},{'heading':'<b>'},{'accent':'red'},{'events':[]},{'predicate':'cc'},{'prompt':'a'*27}]:
    reject(z.build,todo|bad)
print('PASS six object rejections')
for raw in [pack[:-1],b'broken',pack[:32]+b'x'+pack[33:]]:
    restored,changed=z.restore(todo,raw)
    assert changed and z.export(base,restored)==image
print('PASS three repairs from known good manifest including valid-length corruption')
after=todo|{'heading':'Today'}
change=z.delta(todo,after)
assert z.update(image,change,after)==z.build(after)[1]
assert len(change)==84
reject(z.update,bytes(len(image)),change,after)
reject(z.update,image,change[:-1]+b'X',after)
assert z.update(image,Path('books.delta').read_bytes(),books)==z.build(books)[1]
assert z.build(books)[0]==Path('books.pz8').read_bytes()
print('PASS 84-byte heading update, wrong base and tamper rejection, second app')
async def check(home):
    from mcp import ClientSession,StdioServerParameters
    from mcp.client.stdio import stdio_client
    p=StdioServerParameters(command=sys.executable,args=[str(z.ROOT/'lab.py'),'stdio'],env={'HOME':home})
    async with stdio_client(p) as (r,w),ClientSession(r,w) as client:
        await client.initialize()
        async def call(tool,**args):
            result=await client.call_tool('zero_'+tool,args)
            assert not result.isError,result.content
            return json.loads(result.content[0].text)
        doc=(await call('create_app'))['template']
        changed=await call('set_property',doc=doc,name='heading',value='Today')
        digest=(await call('verify',doc=changed))['sha256']
        assert digest==z.sha(z.build(after)[1])
        assert (await call('repair',doc=doc,object_hex='00'))['object_hex']==pack.hex()
        assert (await call('delta',before=doc,after=changed))['bytes']==84
        saved=await call('export',doc=changed,sha256=digest)
        path=Path(saved['path'])
        assert path.is_relative_to(home) and path.read_bytes()==z.build(after)[1] and not os.access(path,os.X_OK)
        assert (await client.call_tool('zero_export',dict(doc=changed,sha256=digest))).isError
        print('PASS MCP SDK create, configure, verify, repair, delta, export, refuse overwrite')
if '--mcp' in sys.argv:
    with tempfile.TemporaryDirectory() as home:asyncio.run(check(home))
