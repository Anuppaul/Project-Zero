import json,sys,subprocess,tempfile,unittest,tomllib
from pathlib import Path
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
import bridge as b

ROOT=Path(__file__).resolve().parent.parent
def manifest(data):
    return dict(version=b.VERSION,target=b.TARGET,size=len(data),records=['h'+data.hex()])

class Tests(unittest.IsolatedAsyncioTestCase):
    def test_bad(self):
        m=manifest((ROOT/'pz002/calculator').read_bytes())
        for patch in [dict(size=True),dict(size=b.LIMIT+1),dict(version='2'),dict(target='win'),dict(extra=1),
                      dict(records=['c1,1']),dict(records=['h00','c1,6144']),dict(records=['z6144']),
                      dict(records=['hzz']),dict(records=['z0']),dict(records=['h00']),dict(records=['z6145'])]:
            with self.assertRaises(ValueError):b.validate(m|patch)
        for offset in [0,18,24,32,56]:
            data=bytearray(b.expand(m))
            data[offset:offset+8]=b'\xff'*8
            with self.assertRaises(ValueError):b.validate(manifest(data))
    def test_copy(self):
        self.assertEqual(b.expand(dict(version=b.VERSION,target=b.TARGET,size=64,records=['h6162','c2,60','z2'])),b'ab'*31+bytes(2))
    def test_cli(self):
        for app in ('pz001','pz002'):
            m=manifest((ROOT/app/'calculator').read_bytes())
            result=json.loads(subprocess.check_output([sys.executable,b.__file__,'validate'],input=json.dumps(m).encode()))
            self.assertIn(result['sha256']+'  '+app+'/calculator',(ROOT/'SHA256SUMS').read_text())
    async def test_hosts(self):
        for host in ('codex','claude','vscode','generic'):
            config=b.config(host)
            obj=tomllib.loads(config) if host=='codex' else json.loads(config)
            spec=next(iter(obj.values()))['project_zero']
            with tempfile.TemporaryDirectory() as d:
                spec['args']+=['--out',d]
                async with stdio_client(StdioServerParameters(**spec)) as (rd,wr):
                    async with ClientSession(rd,wr) as s:
                        await s.initialize()
                        self.assertEqual({t.name for t in (await s.list_tools()).tools},{'pz_contract','pz_validate','pz_save'})
                        contract=await s.call_tool('pz_contract',{})
                        self.assertEqual(contract.structuredContent,b.contract())
                        data=(ROOT/'pz002/calculator').read_bytes()
                        args={'manifest':manifest(data)}
                        self.assertTrue((await s.call_tool('pz_validate',{'manifest':{}})).isError)
                        checked=await s.call_tool('pz_validate',args)
                        self.assertFalse(checked.isError)
                        self.assertTrue((await s.call_tool('pz_save',args|{'sha256':'bad'})).isError)
                        self.assertFalse(list(Path(d).iterdir()))
                        args['sha256']=checked.structuredContent['sha256']
                        result=await s.call_tool('pz_save',args)
                        self.assertFalse(result.isError)
                        path=Path(result.structuredContent['path'])
                        self.assertEqual(path.read_bytes(),data)
                        if sys.platform!='win32':self.assertEqual(path.stat().st_mode&0o111,0)
                        self.assertTrue((await s.call_tool('pz_save',args)).isError)
                        print(host,'config + SDK handshake + PZ-002 round trip OK')
if __name__=='__main__':unittest.main()
