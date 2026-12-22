"""R7 dictionary lab. Read approved samples as data only."""
from collections import Counter, defaultdict
from pathlib import Path
from hashlib import sha256
import argparse, json, re, sys, urllib.request
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import bridge

ROOT = Path(__file__).resolve().parents[2]
FORMAT = 'PZ-DICT/1'
WIDTHS = (4, 6, 8, 12, 16)
def compact(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'))
def digest(x):
    return sha256(x).hexdigest()
def read(path):
    with Path(path).open('rb') as f:
        return f.read(bridge.LIMIT+1)
def check(b):
    if not 64<=len(b)<=bridge.LIMIT or b[7] not in (0,3):
        raise ValueError('unsupported image size or ABI')
    bridge.inspect_image(b)

def collect(lock, online=False):
    files={}
    for item in lock:
        repo,rev,path,h=[item[k] for k in ('repo','commit','path','sha256')]
        if not (re.fullmatch(r'[\w.-]+/[\w.-]+',repo) and re.fullmatch('[a-f0-9]{40}',rev)
                and re.fullmatch('[a-f0-9]{64}',h) and re.fullmatch(r'[\w./-]+',path)
                and '..' not in path and not path.startswith('/') and item.get('license')):
            raise ValueError('unapproved source metadata')
        if online:
            url=f'https://raw.githubusercontent.com/{repo}/{rev}/{urllib.parse.quote(path)}'
            with urllib.request.urlopen(url,timeout=20) as response:
                data=response.read(bridge.LIMIT+1)
        else:
            local=(ROOT/path).resolve()
            if not local.is_relative_to(ROOT) or not local.is_file():
                raise ValueError('invalid local path')
            data=read(local)
        if digest(data)!=h:
            raise ValueError('digest mismatch for '+path)
        check(data)
        files[h]=data
    return files

def learn(files):
    if not 2<=len(files)<=32 or sum(map(len,files.values()))>4*bridge.LIMIT:
        raise ValueError('need 2–32 distinct images, 4 MiB total maximum')
    # Keep candidates shared across files. Limit memory by sampling fixed prefixes.
    candidates=[]
    for width in WIDTHS:
        freq,docs=Counter(),Counter()
        for raw in files.values():
            b=raw[:16384]
            counts=Counter(b[i:i+width] for i in range(len(b)-width+1))
            freq.update(counts)
            docs.update(counts.keys())
        for seq,count in freq.items():
            if docs[seq]>=2 and len(set(seq))>=3 and seq.count(0)<=width//2:
                candidates.append(((width-2)*(count-1),seq))
    chosen=[]
    for score,seq in sorted(candidates,key=lambda pair:(-pair[0],pair[1])):
        if not any(seq in entry for entry in chosen):
            chosen.append(seq)
        if len(chosen)==256: break
    if not chosen: raise ValueError('no shared entries')
    return dict(version=FORMAT,target=bridge.TARGET,sources=sorted(files),entries=[x.hex() for x in chosen])

class Dictionary:
    def __init__(self,doc):
        if doc['version']!=FORMAT or doc['target']!=bridge.TARGET or not 1<=len(doc['entries'])<=256:
            raise ValueError('invalid dictionary')
        self.entries=doc['entries']
        self.id=digest(compact(doc).encode())
        self.index=defaultdict(list)
        for i,h in enumerate(self.entries):
            if len(h) not in [2*n for n in WIDTHS] or not re.fullmatch('[a-f0-9]+',h):
                raise ValueError('invalid entry')
            self.index[h[:8]].append((h,'d'+str(i)))
        for matches in self.index.values(): matches.sort(key=lambda x:-len(x[0]))

    def lookup(self,prefix='',offset=0):
        if not re.fullmatch('(?:[0-9a-f]{2}){0,16}',prefix) or not 0<=offset<=256:
            raise ValueError('invalid prefix or offset')
        rows=[('d'+str(i),h) for i,h in enumerate(self.entries) if h.startswith(prefix)]
        return dict(dictionary=self.id,total=len(rows),matches=dict(rows[offset:offset+16]))

    def encode(self,data,enabled=True):
        check(data)
        records=[]
        i=start=0
        while i<len(data):
            if data.startswith(bytes(4),i):
                j=i+4
                while j<len(data) and data[j]==0:j+=1
                token='z'+str(j-i)
            else:
                hits=self.index.get(data[i:i+4].hex(),()) if enabled else ()
                match=next(((h,t) for h,t in hits if data.startswith(bytes.fromhex(h),i)),None)
                if not match:
                    i+=1
                    continue
                h,token=match
                j=i+len(h)//2
            if start<i:records.append('h'+data[start:i].hex())
            records.append(token)
            start=i=j
        if start<i:records.append('h'+data[start:i].hex())
        out=dict(version=bridge.VERSION,target=bridge.TARGET,size=len(data),records=records)
        if enabled:out.update(version=FORMAT,dictionary=self.id)
        if len(records)>8192:raise ValueError('too many records')
        return out

    def translate(self,m):
        if (type(m)!=dict or set(m)!={'version','dictionary','target','size','records'}
            or m['version']!=FORMAT or m['dictionary']!=self.id or type(m['records'])!=list
            or not 1<=len(m['records'])<=8192):
            raise ValueError('dictionary or envelope mismatch')
        rows=[]
        for r in m['records']:
            if type(r)!=str:raise ValueError('invalid record')
            if r.startswith('d'):
                if not re.fullmatch('d(0|[1-9][0-9]{0,2})',r) or int(r[1:])>=len(self.entries):
                    raise ValueError('unknown ID')
                r='h'+self.entries[int(r[1:])]
            rows.append(r)
        return dict(version=bridge.VERSION,target=m['target'],size=m['size'],records=rows)

def serve(d):
    from mcp.server.fastmcp import FastMCP
    app=FastMCP('Zero dictionary',instructions='Read zero_contract first. Query by hex prefix. Never execute outputs.')
    @app.tool()
    def zero_contract()->dict:
        """Return the pinned local dictionary and exact byte manifest rules."""
        return dict(version=FORMAT,dictionary=d.id,target=bridge.TARGET,size='64..1048576',
                    records='1..8192 strings. dN from zero_lookup or '+bridge.contract()['encoding'],
                    fields=['version','dictionary','target','size','records'])
    @app.tool()
    def zero_lookup(prefix:str='',offset:int=0)->dict:
        """Find up to 16 literal byte entries by lowercase hex prefix and result offset."""
        return d.lookup(prefix,offset)
    @app.tool()
    def zero_validate(manifest:dict)->dict:
        """Expand local IDs and inspect basic ELF layout without execution or saving."""
        return bridge.validate(d.translate(manifest))
    app.run(transport='stdio')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('command',choices=['build','lookup','encode','validate','save','stdio'])
    p.add_argument('value',nargs='?',default='')
    p.add_argument('--online',action='store_true')
    p.add_argument('--offset',type=int,default=0)
    p.add_argument('--dictionary',type=Path,default=Path(__file__).with_name('dictionary.json'))
    p.add_argument('--lock',type=Path,default=Path(__file__).with_name('sources.json'))
    a=p.parse_args()
    if a.command=='build':
        lock=json.loads(a.lock.read_text())
        if not 2<=len(lock)<=32: p.error('expected 2..32 sources')
        print(compact(learn(collect(lock,a.online))))
    else:
        d=Dictionary(json.loads(a.dictionary.read_text()))
        if a.command=='stdio':serve(d)
        elif a.command=='lookup':print(compact(d.lookup(a.value,a.offset)))
        elif a.command=='encode':print(compact(d.encode(read(a.value))))
        else:
            raw=sys.stdin.buffer.read(3*bridge.LIMIT+1)
            if len(raw)>3*bridge.LIMIT:p.error('manifest too large')
            m=d.translate(json.loads(raw))
            print(compact(bridge.validate(m) if a.command=='validate' else bridge.save(m,a.value,Path('output'))))
