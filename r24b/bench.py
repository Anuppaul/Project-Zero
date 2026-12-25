"""Matched process and actual stdio MCP validation timings; external harness."""
import asyncio,csv,hashlib,json,os,statistics,subprocess as sp,tempfile,time
from pathlib import Path
from mcp import ClientSession
from mcp.client.stdio import stdio_client
from client import params,result
from test import ROOT,oracle
def measure(exe,f):
 f.seek(0);start=time.perf_counter_ns();p=sp.Popen([exe],stdin=f,stdout=sp.PIPE,stderr=sp.PIPE,env={'PATH':'','LC_ALL':'C'})
 o=p.stdout.read();e=p.stderr.read();_,st,u=os.wait4(p.pid,0);wall=(time.perf_counter_ns()-start)/1e6;p.returncode=os.waitstatus_to_exitcode(st);p.stdout.close();p.stderr.close();assert (p.returncode,e)==(0,b'')
 return o,wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss
async def protocol(t):
 rows=[]
 for rep in (1,2):
  root=t/f'out-{rep}';root.mkdir(mode=0o700)
  start=time.perf_counter_ns()
  async with stdio_client(params(root)) as (read,write):
   async with ClientSession(read,write) as s:
    await s.initialize();rows.append((rep,'initialize',0,(time.perf_counter_ns()-start)/1e6))
    m=json.loads((ROOT/'app/byteaudit-v2.json').read_text());digest=hashlib.sha256((ROOT/'app/byteaudit-v2').read_bytes()).hexdigest()
    for i in range(20):
     start=time.perf_counter_ns();r=result(await s.call_tool('pz_validate',{'manifest':m}));assert r['sha256']==digest;rows.append((rep,'validate',i,(time.perf_counter_ns()-start)/1e6))
    start=time.perf_counter_ns();r=result(await s.call_tool('pz_save',{'manifest':m,'sha256':digest}));assert Path(r['path']).read_bytes()==(ROOT/'app/byteaudit-v2').read_bytes();rows.append((rep,'save',0,(time.perf_counter_ns()-start)/1e6))
 return rows
def main():
 rows=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for v in (1,2):
   heads={'native':ROOT/f'app/byteaudit-v{v}'}
   for opt in ('O0','O3'):
    path=t/f'c-{v}-{opt}';sp.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-s','-'+opt,f'-DV2={v-1}',ROOT/'app/byteaudit.c','-o',path],check=True);heads['C-'+opt]=path
   print('size',v,*[(k,p.stat().st_size) for k,p in heads.items()])
   for rep in (1,2):
    for workload,data in [('small',bytes(range(256))),('large',bytes(range(256))*8192)]:
     want=oracle(data,v)
     with tempfile.TemporaryFile() as f:
      f.write(data);f.flush()
      for group in range(15):
       order=list(heads);order=order[group%3:]+order[:group%3]
       if rep==2:order.reverse()
       for impl in order:
        o,w,c,r=measure(heads[impl],f);assert o==want;rows.append((v,rep,workload,group,impl,w,c,r))
  proto=asyncio.run(protocol(t))
 with (ROOT/'run/benchmark.csv').open('w',newline='') as f:w=csv.writer(f);w.writerow(('version','repeat','workload','group','implementation','wall_ms','wait4_cpu_ms','wait4_maxrss_kib'));w.writerows(rows)
 with (ROOT/'run/mcp-timing.csv').open('w',newline='') as f:w=csv.writer(f);w.writerow(('repeat','operation','iteration','wall_ms'));w.writerows(proto)
 for v in (1,2):
  for rep in (1,2):
   for workload in ('small','large'):
    for impl in ('native','C-O0','C-O3'):
     s=[r for r in rows if r[:3]==(v,rep,workload) and r[4]==impl];print(v,rep,workload,impl,*[round(statistics.median(r[i] for r in s),3) for i in (5,6,7)])
 for rep in (1,2):
  for op in ('initialize','validate','save'):
   print('MCP',rep,op,round(statistics.median(r[3] for r in proto if r[:2]==(rep,op)),3))
 print('timed app launches',len(rows),'protocol operations',len(proto))
if __name__=='__main__':main()
