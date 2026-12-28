// External lab sampler. Only the owned child is observed; no injected code.
import {readFileSync, statSync, fstatSync, openSync, readSync, closeSync} from 'node:fs';
import {basename, dirname, relative, resolve} from 'node:path';
import {createHash} from 'node:crypto';
import {spawn} from 'node:child_process';
import assert from 'node:assert/strict';

const text = p => readFileSync(p,'utf8');
const metric = (data,name) => {
  const m=data.match(new RegExp('^'+name+':\\s+(\\d+) kB$','m'));
  if (!m) throw Error('unavailable memory metric '+name);
  return Number(m[1]);
};
const start = pid => text('/proc/'+pid+'/stat').split(') ').at(-1).split(' ')[19];
const device = dev => [
  ((dev>>8n)&0xfffn)|((dev>>32n)&0xfffff000n),
  (dev&0xffn)|((dev>>12n)&0xffffff00n)
];
function identity(st,major,minor,inode) {
  const [ma,mi]=device(st.dev);
  return st.isFile() && BigInt.asUintN(64,st.ino)===BigInt(inode) && ma===BigInt('0x'+major) && mi===BigInt('0x'+minor);
}
export function capture(child,python,label) {
  assert.ok(child.pid && child.exitCode===null);
  const pid=child.pid, token=start(pid);
  const rollup=text('/proc/'+pid+'/smaps_rollup');
  const status=text('/proc/'+pid+'/status');
  const memory={rss_kib:metric(rollup,'Rss'),pss_kib:metric(rollup,'Pss'),
    private_kib:metric(rollup,'Private_Clean')+metric(rollup,'Private_Dirty'),
    swap_kib:metric(rollup,'Swap'),peak_rss_kib:metric(status,'VmHWM')};
  const maps=text('/proc/'+pid+'/maps');
  const byId=new Map(), unresolved=[];
  const prefix=resolve(dirname(dirname(python)));
  for (const line of maps.trimEnd().split('\n')) {
    const match=line.match(/^[0-9a-f]+-[0-9a-f]+\s+\S+\s+[0-9a-f]+\s+([0-9a-f]+):([0-9a-f]+)\s+(\d+)\s*(.*)$/);
    assert.ok(match,'invalid proc maps row');
    const [,ma,mi,ino,path]=match;
    if (ino==='0'||!path.startsWith('/'))continue;
    const key=ma+':'+mi+':'+ino;
    if(byId.has(key))continue;
    byId.set(key,null);
    if(path.endsWith(' (deleted)')){unresolved.push('deleted mapping');continue;}
    let fd;
    try {
      fd=openSync(path,'r');
      const st=fstatSync(fd,{bigint:true});
      if(!identity(st,ma,mi,ino))throw Error('mapping identity mismatch');
      const magic=Buffer.alloc(4);
      if(readSync(fd,magic,0,4,0)!==4||!magic.equals(Buffer.from([0x7f,0x45,0x4c,0x46])))continue;
      const b=readFileSync(fd);
      // readSync with explicit position did not move descriptor offset.
      if(b.length!==Number(st.size)||!b.subarray(0,4).equals(magic))throw Error('mapped file changed');
      const hash=createHash('sha256').update(b).digest('hex');
      const after=fstatSync(fd,{bigint:true}),named=statSync(path,{bigint:true});
      if(!identity(named,ma,mi,ino)||!identity(after,ma,mi,ino)||after.size!==st.size||after.mtimeNs!==st.mtimeNs||after.ctimeNs!==st.ctimeNs)throw Error('mapped file changed');
      const rel=relative(prefix,path),candidate=!rel.startsWith('..')&&!rel.startsWith('/');
      byId.set(key,{scope:candidate?'candidate':'host',name:candidate?rel:basename(path),bytes:b.length,sha256:hash});
    } catch(e) { unresolved.push('unreadable or changed mapped file'); } finally { if(fd!==undefined)closeSync(fd); }
  }
  assert.equal(start(pid),token,'child changed');
  assert.equal(child.exitCode,null);
  const elves=[...byId.values()].filter(Boolean).sort((a,b)=>JSON.stringify(a).localeCompare(JSON.stringify(b)));
  return {label,memory,elf_files:elves,elf_logical_bytes:elves.reduce((a,b)=>a+b.bytes,0),unresolved_mapped_files:unresolved.length};
}

export async function idle(python) {
  const child=spawn(python,['-I','-B','-c','import sys; print("READY",flush=True); sys.stdin.read()'],
    {stdio:['pipe','pipe','pipe'],env:{PATH:'/usr/bin:/bin',LANG:'C.UTF-8',PYTHONDONTWRITEBYTECODE:'1'}});
  let timer;
  const closed=new Promise((resolve,reject)=>{child.once('error',reject);child.once('close',(code)=>resolve(code));});
  try {
    await Promise.race([new Promise((resolve,reject)=>{
      let data='';child.stdout.on('data',b=>{data+=b;if(data==='READY\n')resolve();});
      child.once('error',reject);child.once('exit',()=>reject(Error('idle child exited')));
    }),new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('idle timeout')),10000);})]);
    const result=capture(child,python,'idle_interpreter');
    child.stdin.end();
    assert.equal(await closed,0);
    return result;
  } finally {clearTimeout(timer);if(child.exitCode===null)child.kill();}
}
