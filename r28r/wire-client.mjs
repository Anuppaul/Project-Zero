// Independent external Node.js stdio protocol conformance client.
// No model, SDK dependency, executable candidate launch or compiler.
import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {readFileSync, readdirSync, statSync, unlinkSync, mkdirSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve, dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';

const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const [baseArg,outArg,python='python3']=process.argv.slice(2);
if(!baseArg||!outArg) throw Error('usage: node wire-client.mjs LAB_BASE NEW_OUT [PYTHON]');
const base=resolve(baseArg),out=resolve(outArg);
const admin=join(base,'administrative'),managed=join(base,'managed'),anchor=join(base,'anchor');
const active=join(managed,'project-zero-dbes-1.1.0-rc.1-lab-linux-x86_64'),kit=join(active,'sdk');
const launcher=join(admin,'project-zero-dbes-host-launch-kit-1.1.0-lab.1-linux-x86_64','launch','host_launch.py');
const authority=JSON.parse(readFileSync(join(base,'context.json'),'utf8')).authority_snapshot_sha256;
mkdirSync(out,{mode:0o700}); // must be fresh
const sha=b=>createHash('sha256').update(b).digest('hex');
const b64=b=>b.toString('base64');
const u32=(...v)=>{const b=Buffer.alloc(v.length*4);v.forEach((x,i)=>b.writeUInt32LE(x,i*4));return b;};
const bytes=(...p)=>Buffer.concat(p);
const child=spawn(python,['-I','-B',launcher,'--overlay-parent',admin,'mcp','--control',admin,'--parent',managed,'--anchor',anchor,'--out',out],
 {stdio:['pipe','pipe','pipe'],env:{PATH:process.env.PATH||'/usr/bin:/bin',LANG:'C.UTF-8',PYTHONDONTWRITEBYTECODE:'1'}});
const pending=new Map();let seq=0,failed=null,stderrBytes=0,maxResponseBytes=0,maxRequestBytes=0;
child.stderr.on('data',b=>{stderrBytes+=b.length;});
const fail=e=>{failed=e;for(const {reject,timer} of pending.values()){clearTimeout(timer);reject(e);}pending.clear();};
child.once('error',fail);child.stdin.on('error',fail);
const exit=new Promise(r=>child.once('close',(code,signal)=>{if(pending.size)fail(Error('server exited'));r({code,signal});}));
const reader=createInterface({input:child.stdout,crlfDelay:Infinity});
reader.on('line',line=>{
 try{
  const n=Buffer.byteLength(line);maxResponseBytes=Math.max(n,maxResponseBytes);
  if(n>8*1024*1024)throw Error('response exceeds test bound');
  const msg=JSON.parse(line);
  assert.equal(msg.jsonrpc,'2.0');
  if(!Object.hasOwn(msg,'id'))return;
  const item=pending.get(msg.id);if(!item)throw Error('unexpected response identifier');
  pending.delete(msg.id);clearTimeout(item.timer);item.resolve(msg);
 }catch(e){fail(e);child.kill();}
});
function send(method,params={},notify=false){
 if(failed)throw failed;
 const id=++seq, message={jsonrpc:'2.0',method,params,...(notify?{}:{id})};
 const line=JSON.stringify(message)+'\n';maxRequestBytes=Math.max(maxRequestBytes,Buffer.byteLength(line));
 if(notify){child.stdin.write(line);return;}
 return new Promise((resolve,reject)=>{
  const timer=setTimeout(()=>{pending.delete(id);reject(Error('request timeout: '+method));child.kill();},30000);
  pending.set(id,{resolve,reject,timer});child.stdin.write(line);
 });
}
async function rpc(method,params){const x=await send(method,params);assert.ok(!x.error,method+': '+JSON.stringify(x.error));return x.result;}
const results=[];function check(name,condition){assert.ok(condition,name);results.push({case:name,status:'PASS'});}
const equal=(a,b)=>Buffer.isBuffer(a)&&a.equals(b);
const valid=x=>x?.ok===true&&x.executed===false;
const denied=x=>x?.ok===false&&x.executed===false;
const path=(...p)=>join(kit,...p);
const raw=(...p)=>readFileSync(path(...p));
async function tool(name,args={}){
 const r=await rpc('tools/call',{name,arguments:args});
 assert.ok(!r.isError,name+' tool error');
 const text=r.content.find(x=>x.type==='text');
 const body=JSON.parse(text.text);
 if(r.structuredContent!==undefined)assert.deepEqual(r.structuredContent,body);
 return body;
}
const noFiles=()=>readdirSync(out).length===0;
function patch(old,next,offset,oldLen,newBytes){
 return bytes(Buffer.from('PZPAT01\0'),u32(old.length,next.length,1,0),Buffer.from(sha(old),'hex'),Buffer.from(sha(next),'hex'),u32(offset,oldLen,newBytes.length,0),old,newBytes);
}
try{
 const initialize=await rpc('initialize',{protocolVersion:'2025-03-26',capabilities:{},clientInfo:{name:'project-zero-independent-node-wire-test',version:'1.0'}});
 check('MCP negotiation',initialize.protocolVersion==='2025-03-26'&&initialize.serverInfo.name==='Project Zero versioned native authoring');
 send('notifications/initialized',{},true);
 const inventory=await rpc('tools/list',{});
 const names=inventory.tools.map(x=>x.name).sort();
 const expected=['pz_author','pz_author_v2'].flatMap(p=>['build','contract','repair','save','validate'].map(s=>p+'_'+s)).sort();
 check('ten declared tools',JSON.stringify(names)===JSON.stringify(expected));
 for(const t of inventory.tools){
  check('annotation '+t.name,t.annotations.readOnlyHint===!t.name.endsWith('_save')&&t.annotations.openWorldHint===false);
 }
 const fixtures=join(active,'authoring');
 const old=readFileSync(join(fixtures,'csv-profile-v1')),next=readFileSync(join(active,'apps','csv-profile'));
 const fwd=readFileSync(join(fixtures,'forward.pzp'));
 const pins=['b16fd3b7f97382f1c3526149be993acad084291d0792987bc1e5f52513b9243c','361f0ef9624cdeac97b35eef6df4919ed94fc7bdc7ccb7c42655dec5eae8d105'];
 let canonical;
 // Two concurrent requests exercise response ID correlation through the wire.
 const contracts=await Promise.all([tool('pz_author_contract'),tool('pz_author_v2_contract')]);
 for(const [i,prefix,catName,fixture] of [[0,'pz_author','r26b.pzc','native-relay'],[1,'pz_author_v2','catalog.pzc','text-fingerprint']]){
  const c=contracts[i],catalog=raw('catalogs',catName);
  check('contract '+prefix,c.version==='PZ-AUTHOR/'+(i+1)&&c.catalog_sha256===pins[i]&&equal(Buffer.from(c.catalog_b64,'base64'),catalog)&&sha(catalog)===pins[i]);
  check('authenticated receipt '+prefix,c.authority_snapshot_sha256===authority&&c.control_manifest_sha256==='f5051e35228122080bdbe66ae4dcc56154d776b3f2d72c2fedfa174e61968c58'&&c.dispatcher_sha256==='972c55ad6dbcd9984b7f82af5c33958b9e195c247fbe387b8655aa6027b1d749');
  check('catalog filename '+prefix,c.catalog.includes('catalogs/'+catName+';'));
  check('catalog descriptors '+prefix,c.catalog_entries.length===(i?20:11));
  const docs=Object.entries(c.abi_documents);
  check('ABI document count '+prefix,docs.length===(i?8:4));
  for(const [name,d] of docs)check('ABI bytes '+prefix+' '+name,equal(Buffer.from(d.text),raw('abi',name))&&sha(Buffer.from(d.text))===d.sha256);
  const w=raw('requests',fixture+'.pzs'),elf=raw('examples',fixture);
  const b=await tool(prefix+'_build',{request_b64:b64(w)});
  check('build authority receipt '+prefix,b.authority_snapshot_sha256===authority&&b.dispatcher_sha256==='972c55ad6dbcd9984b7f82af5c33958b9e195c247fbe387b8655aa6027b1d749');
  check('exact build '+prefix,valid(b)&&!b.saved&&b.sha256===sha(elf)&&equal(Buffer.from(b.image_b64,'base64'),elf));
  const v=await tool(prefix+'_validate',{image_b64:b.image_b64});
  check('exact validate '+prefix,valid(v)&&v.sha256===sha(elf)&&v.inspection.status===0);
  const r=await tool(prefix+'_repair',{patch_b64:b64(fwd),before_sha256:sha(old),after_sha256:sha(next)});
  check('historical repair '+prefix,valid(r)&&equal(Buffer.from(r.image_b64,'base64'),next));
  check('no implicit publication '+prefix,noFiles());
  const wrong=await tool(prefix+'_save',{image_b64:b.image_b64,sha256:'0'.repeat(64)});
  check('wrong save hash '+prefix,denied(wrong)&&noFiles());
  const results=await Promise.all([tool(prefix+'_save',{image_b64:b.image_b64,sha256:b.sha256}),tool(prefix+'_save',{image_b64:b.image_b64,sha256:b.sha256})]);
  check('concurrent exclusive publication '+prefix,results.filter(valid).length===1&&results.filter(denied).length===1);
  const saved=results.find(valid),file=join(out,b.sha256+'.elf');
  check('saved exact nonexecutable bytes '+prefix,saved.saved===true&&saved.path===file&&equal(readFileSync(file),elf)&&(statSync(file).mode&0o777)===0o600);
  unlinkSync(file);
  if(i)canonical=catalog;
 }
 check('foreign catalog refused',denied(await tool('pz_author_build',{request_b64:b64(raw('requests','text-fingerprint.pzs'))})));
 check('foreign catalog refused inverse',denied(await tool('pz_author_v2_build',{request_b64:b64(raw('requests','native-relay.pzs'))})));
 const malformed=await rpc('tools/call',{name:'pz_author_v2_build',arguments:{}});
 check('missing argument MCP schema refusal',malformed.isError===true);
 check('invalid base64 refused',denied(await tool('pz_author_v2_validate',{image_b64:'YQ'})));
 // Boundary fixture: exact literal UD2 plus zero-fill data, never executed.
 const max=contracts[1].max_elf,lit=Buffer.alloc(max-288);lit[0]=0x0f;lit[1]=0x0b;
 const wire=bytes(Buffer.from('PZSDK01\0'),u32(1,canonical.length,1,0,0,0,lit.length,0),canonical,u32(0,0,lit.length,lit.length,1,0),Buffer.from(sha(lit),'hex'),lit);
 const large=await tool('pz_author_v2_build',{request_b64:b64(wire)});
 check('1 MiB native build over wire',valid(large)&&large.size===max);
 const img=Buffer.from(large.image_b64,'base64');
 check('1 MiB exact literal and identity',img.length===max&&equal(img.subarray(288),lit)&&sha(img)===large.sha256);
 const val=await tool('pz_author_v2_validate',{image_b64:large.image_b64});
 check('1 MiB native inspect over wire',valid(val)&&val.sha256===sha(img));
 const changed=Buffer.from(img);changed[changed.length-1]=0x7f;
 const fullPatch=patch(img,changed,0,img.length,changed);
 const repaired=await tool('pz_author_v2_repair',{patch_b64:b64(fullPatch),before_sha256:sha(img),after_sha256:sha(changed)});
 check('2 MiB native patch wire round trip',valid(repaired)&&equal(Buffer.from(repaired.image_b64,'base64'),changed));
 check('oversize ELF refused',denied(await tool('pz_author_v2_validate',{image_b64:b64(Buffer.concat([img,Buffer.of(0)]))})));
 check('large no implicit output',noFiles());
 const s=await tool('pz_author_v2_save',{image_b64:repaired.image_b64,sha256:sha(changed)});
 check('1 MiB explicit save',valid(s)&&equal(readFileSync(s.path),changed)&&(statSync(s.path).mode&0o777)===0o600);
 unlinkSync(s.path);
 check('output clean',noFiles());
 child.stdin.end();
 const ended=await Promise.race([exit,new Promise((_,reject)=>setTimeout(()=>reject(Error('server shutdown timeout')),5000).unref())]);
 check('server clean shutdown',ended.code===0);
 console.log(JSON.stringify({client:'independent Node.js MCP against native-installed R28-Q launch kit',node:process.version,serverProtocol:initialize.protocolVersion,maxRequestBytes,maxResponseBytes,stderrBytes,results},null,2));
}catch(e){	child.kill();await exit;throw e; }
