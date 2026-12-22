import io,json
from unittest.mock import patch
from discover import discover
from zero import ROOT,collect,learn
from pathlib import Path
lock=json.loads(Path(__file__).with_name('sources.json').read_text())
data={item['path']:(ROOT/item['path']).read_bytes() for item in lock}
data.update({'duplicate':next(iter(data.values())),'script':b'#!'+bytes(200)})
tree=dict(tree=[dict(path=p,type='blob',mode='100755',size=len(b)) for p,b in data.items()])
def reply(url,timeout):
    if '/git/trees/' in url:return io.BytesIO(json.dumps(tree).encode())
    return io.BytesIO(data[url.split(lock[0]['commit']+'/')[1]])
with patch('urllib.request.urlopen',side_effect=reply):
    candidates=discover(lock[0]['repo'],lock[0]['commit'],'Apache-2.0')
    assert len(candidates)==3
    assert learn(collect(candidates,True))==learn(collect(lock))
    candidates[0]['sha256']='0'*64
    try:collect(candidates,True)
    except ValueError:pass
    else:raise AssertionError('digest mismatch accepted')
print('PASS simulated GitHub tree, deduplication, script rejection, online rebuild, altered digest rejection')
