"""External evidence-aware acceptance ledger; never self-certifies production."""
import argparse,csv,json,pathlib,sys
if not __debug__:raise RuntimeError('Do not disable acceptance checks')
R=pathlib.Path(__file__).resolve().parent
def rows(v):
 result=v['results'];assert isinstance(result,list) and result and all(x['status']=='PASS' and isinstance(x['case'],str) for x in result)
 names=[x['case'] for x in result];assert len(names)==len(set(names));return set(names)
def audit(folder):
 folder=pathlib.Path(folder);read=lambda n:json.loads((folder/n).read_bytes())
 node=read('node-evidence.json');codex=read('codex-evidence.json');dep=read('dependency-evidence.json');physical=read('physical-preflight.json');synthetic=read('synthetic-receipt.json')
 n=rows(node);c=rows(codex)
 assert len(n)==63 and {'MCP negotiation','ten declared tools','server clean shutdown','authenticated receipt pz_author','authenticated receipt pz_author_v2','2 MiB native patch wire round trip'}<=n
 assert node['serverProtocol']=='2025-03-26' and node['maxRequestBytes']>=2*1024*1024 and node['maxResponseBytes']>=1024*1024
 assert {'actual Codex discovers ten tools','actual Codex app-server initialize','isolated Codex config removal'}<=c
 for v in ('','_v2'):
  for tool in ('contract','build','validate','repair','save'):assert 'Codex schema pz_author'+v+'_'+tool in c
 status=codex['thread_acceptance'];assert status in ('PASS','BLOCKED')
 if status=='PASS':
  assert codex['blocker'] is None and 'actual read-only Codex thread created' in c
  for v in ('','_v2'):
   for op in ('contract','build','validate','repair','explicit save','duplicate refusal'):assert 'pz_author'+v+' real Codex '+op in c
 else:assert isinstance(codex['blocker'],str) and len(c)==16 and 'actual read-only Codex thread created' not in c
 assert dep['schema']=='PZDBES-DEPENDENCY-AUDIT-1';elf=dep['native_ELFs'];m=dep['optional_mcp'];maps=dep['observed_mappings']
 assert elf['elf_path_count']==len(elf['rows'])==elf['static_count']+elf['dynamic_count']
 assert elf['elf_path_bytes']==sum(x['size'] for x in elf['rows'])
 assert elf['unique_elf_count']==len({x['sha256'] for x in elf['rows']})
 assert elf['unique_elf_bytes']==sum({x['sha256']:x['size'] for x in elf['rows']}.values())
 assert all(x['kind']=='static' or x['direct_needed']==['libsodium.so.23'] for x in elf['rows'])
 assert m['package_count']==len(m['packages']) and m['edge_count']==len(m['edges'])
 assert m['hashed_record_entries']==sum(x['hashed'] for x in m['packages']) and m['verified_record_entries']==sum(x['verified'] for x in m['packages']) and m['verified_record_entries']<=m['hashed_record_entries']
 assert m['issues'] or m['verified_record_entries']==m['hashed_record_entries']
 assert maps['native_transition']['status'] in ('PASS','BLOCKED') and maps['optional_mcp_process']['status'] in ('PASS','BLOCKED')
 assert maps['loader_resolved_disk_bytes']==sum(maps['loader_resolved_disk_files'].values()) and any(k.startswith('libsodium.so') for k in maps['loader_resolved_disk_files'])
 assert physical['schema']=='PZDBES-PHYSICAL-RECEIPT-1' and physical['status'] in ('BLOCKED','FAIL','SELF_ATTESTED_GUI_PASS')
 if physical['status']=='SELF_ATTESTED_GUI_PASS':assert physical['physical_witness'] and physical['gui_output_matches'] and physical['preflight']['ubuntu_26_04']
 assert synthetic['schema']=='PZDBES-HOSTED-ARTIFACT-RECEIPT-1' and synthetic['evidence_kind']=='SYNTHETIC_EXTERNAL_ORACLE_NO_MODEL_REQUEST'
 assert synthetic['exact_native_replay']=='PASS' and synthetic['exclusive_save']=='PASS' and synthetic['bounded_isolated_execution']=='PASS'
 assert synthetic['provider_provenance']=='UNVERIFIED' and synthetic['hosted_model_acceptance']=='OPEN'
 with (folder/'receipt-cases.csv').open() as f:receipts=list(csv.DictReader(f))
 assert len(receipts)==17 and all(x['result']=='PASS' for x in receipts)
 def g(id,phase,state,evidence,remaining):return {'gate':id,'phase':phase,'status':state,'evidence':evidence,'remaining':remaining}
 gates=[
 g('search-characterization',1,'LAB_PARTIAL','R18..R22 evidence; R18 typing CPU 3.999% not 1%','Physical repeated latency/CPU and final optimization/comparisons'),
 g('core-functional',2,'LAB_VERIFIED','R25-G 7/7 bounded Core gates','Not universal generation or production security'),
 g('sdk-functional',2,'LAB_VERIFIED','R26-G 7/7 bounded SDK gates','Versioned Linux x86-64 subset only'),
 g('independent-apps',3,'LAB_VERIFIED','R24-A..E and R25-G/R26-F/G independent CLI/GUI/storage/network and maintenance','Physical/accessibility, final fair baseline comparisons'),
 g('native-authoring',4,'LAB_VERIFIED','R27-B, R28-I..Q signed active authoring, explicit repair and exclusive save','No arbitrary candidate execution or universal unsupported hosts'),
 g('current-node-wire',4,'LAB_VERIFIED',f'{len(n)} current native-installed Node cases','Local protocol not a model'),
 g('codex-discovery',4,'LAB_VERIFIED','Actual installed Codex discovery, 10 tools and schemas','Thread and provider separately'),
 g('codex-thread',4,'LAB_VERIFIED' if status=='PASS' else 'BLOCKED',f'{len(c)} actual client cases; thread {status}','Actual supported read-only thread calls if blocked; no sandbox bypass'),
 g('hosted-model',4,'OPEN','Synthetic challenge receipt only; exact native replay and isolated known-byte execution','Actual provider-generated artifact and independently reviewable provenance/telemetry'),
 g('flat-delivery',5,'LAB_VERIFIED','R28-Q 16-member set, 26 selectors, signed active lab lifecycle, exact recovery','Production trust and external environments'),
 g('runtime-security',5,'LAB_VERIFIED','R28-H..Q sealed bytes, descriptors, locks, fail-closed and recovery','Hostile same UID/namespace, external threat/production review'),
 g('dependency-record',5,'BLOCKED' if m['issues'] else 'LAB_VERIFIED',f'{m["verified_record_entries"]}/{m["hashed_record_entries"]} verified installed RECORD; {len(m["issues"])} issues','Independent wheel hashes, resolve discrepancy without modifying managed environment'),
 g('dependency-footprint',5,'LAB_PARTIAL' if maps['native_transition']['status']=='BLOCKED' or maps['optional_mcp_process']['status']=='BLOCKED' else 'LAB_VERIFIED','Actual installed ELF/closure, loader-resolved disk and available process maps','No RSS/PSS/peak guarantee; blocked maps not zero'),
 g('legal-vulnerability',5,'OPEN','License-file references only','Independent SBOM/legal/security attestations'),
 g('production-signing',5,'OPEN','Public laboratory root/release records; digest-pinned detached bootstraps','Trusted production provisioning, private key custody, revocation, external monotonic freshness'),
 g('physical-desktop',5,'BLOCKED' if physical['status']=='BLOCKED' else 'OPEN','Physical preflight/owner receipt '+physical['status'],'Actual target machine and independent review; no auto hardware claim'),
 g('accessibility',5,'OPEN','R24-D fixed GUI; keyboard-only/AT-SPI and WM_DELETE_WINDOW absent','Native keyboard and focus, WM close, independently tested accessibility and real compositor'),
 g('physical-durability',5,'OPEN','Lab fsync/rename/SIGKILL and recovery only','Actual power-loss with disposable image/device and independent evidence'),
 g('final-fair-comparison',5,'DEFERRED','Native-only historical metrics; no final matched C benchmark','Functional release first, matched reuse/model telemetry/resource measurements'),
 g('original-os',6,'NOT_STARTED','Original OS direction retained; DBES production gates open','Start VM-only binary-authored OS program after phase 5')]
 return {'schema':'PZDBES-RELEASE-ACCEPTANCE-AUDIT-1','baseline_commit':'dbbeeeb678d1e51e3b24104ae98dd7b5294fdd5c','dbes_production':'NOT_ACCEPTED','project_complete':False,'gates':gates,'counts':{'node':len(n),'codex':len(c),'receipt_contract':len(receipts)},'trust':'Local evidence ledger, not external attestation'}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--evidence',type=pathlib.Path,default=R);ap.add_argument('--out',type=pathlib.Path,required=True);ap.add_argument('--require-production',action='store_true');a=ap.parse_args()
 o=audit(a.evidence);a.out.write_text(json.dumps(o,sort_keys=True,indent=2)+'\n');print(len(o['gates']),'gate dispositions; DBES production NOT_ACCEPTED')
 return 3 if a.require_production else 0
if __name__=='__main__':sys.exit(main())
