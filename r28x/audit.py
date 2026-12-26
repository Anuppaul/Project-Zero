"""Local evidence ledger update; not production attestation or a trust anchor."""
import argparse,csv,hashlib,json,pathlib,sys
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
if not __debug__:raise RuntimeError('assertions required')
BASE=ROOT/'r28r/gate-audit.json'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def labels(folder,n,count,required):
 lines=(folder/n).read_text().splitlines();assert len(lines)==count and len(set(lines))==count and set(required)<=set(lines),n
 return lines
def audit(folder,base=BASE,local=ROOT/'r28w/local-gate.json'):
 folder=pathlib.Path(folder)
 old=json.loads(pathlib.Path(base).read_bytes());lg=json.loads(pathlib.Path(local).read_bytes())
 assert old['schema']=='PZDBES-RELEASE-ACCEPTANCE-AUDIT-1' and old['dbes_production']=='NOT_ACCEPTED' and old['project_complete'] is False
 g=old['gates'];by={x['gate']:x for x in g};assert len(g)==len(by)==20
 pinned={'codex-thread':'BLOCKED','hosted-model':'OPEN','dependency-record':'BLOCKED','legal-vulnerability':'OPEN','production-signing':'OPEN','physical-desktop':'BLOCKED','physical-durability':'OPEN','final-fair-comparison':'DEFERRED','original-os':'NOT_STARTED','accessibility':'OPEN'}
 assert all(by[n]['status']==s for n,s in pinned.items())
 assert lg['filesystem_gate_complete'] is False and all(lg[n]['status']=='BLOCKED' and lg[n]['passing_groups']==0 for n in ('actual_local_Xorg','filesystem_path_peer'))
 a=labels(folder,'native.txt',255,['v7.elf exact native build','inventory-summary.elf exact native build','csv-profile.elf exact native build','full 3120 row boundary','3121st row refused without summary','saved originals remain non-executable','fragmented EOF exact aggregate','broken output pipe explicit I/O exit not SIGPIPE'])
 w=labels(folder,'workflow.txt',7,[
  'direct kernel pipe v7 -> inventory-summary.elf mixed: producer=0, consumer=0, exact report',
  'direct kernel pipe v7 -> csv-profile.elf mixed: producer=0, consumer=0, exact report',
  'direct kernel pipe v7 -> inventory-summary.elf empty: producer=0, consumer=0, exact report',
  'direct kernel pipe v7 -> csv-profile.elf empty: producer=0, consumer=0, exact report',
  'direct kernel pipe v7 -> inventory-summary.elf cancel: producer=143, consumer=0, exact report',
  'direct kernel pipe v7 -> inventory-summary.elf disconnect: producer=3, consumer=0, exact report',
  'workflow acceptance requires both exit statuses; cancellation and disconnect are not successful workflows'])
 names=[f'{family} {state}' for family in ('IPv4','IPv6') for state in ('listening sink rejected before transfer','unconnected sink rejected','blocking connected sink exact rows and flags','nonblocking connected sink exact rows and flags','shutdown write sink refused without row')]+['named FIFO blocking sink exact rows and flags','named FIFO nonblocking sink exact rows and flags']
 s=labels(folder,'sinks.txt',12,names)
 # Fixed EXPECTED snapshots from external input actions, not intercepted wire data.
 rows=list(csv.reader((folder/'expected-snapshots.csv').read_text().splitlines()))
 assert rows==[['000001','000000','000000'],['000001','010001','000001'],['000000','010001','000001'],['000000','000000','000000'],['000000','000000','000000']]
 inv=json.loads((folder/'inventory-summary.elf.json').read_bytes());pr=json.loads((folder/'csv-profile.elf.json').read_bytes())
 assert inv=={'rows':5,'first':[1,0,0],'last':[0,0,0],'min':[0,0,0],'max':[1,10001,1]}
 assert pr=={'bytes':105,'rows':5,'fields':15,'empty_fields':0,'quoted_fields':0,'min_columns':3,'max_columns':3,'ragged_rows':0}
 # Advance only dispositions supported by actual new evidence. Leave every other prior gate unchanged.
 by['independent-apps']['evidence']+='; R28-X actual native GUI->schema summary/CSV Profile kernel pipes'
 by['native-authoring']['evidence']+='; R28-X both pinned catalog generations, all three exact build/validate/save'
 by['accessibility'].update(status='LAB_PARTIAL',evidence='R28-S..W actual private Xorg keyboard/focus, mapping and standard WM close compatibility; no desktop compositor or assistive-technology observation',remaining='Independent authorized desktop WM/compositor and AT-SPI/accessibility acceptance')
 def add(gate,status,evidence,remaining):
  g.append(dict(gate=gate,phase=5,status=status,evidence=evidence,remaining=remaining))
 add('native-application-workflow','LAB_VERIFIED','7 actual private Xorg direct kernel pipe groups; 255 native schema/author groups','Caller must check both exit statuses; physical/durable consumer and general integration remain external')
 add('native-export-sinks','LAB_PARTIAL','R28-W 17 groups plus R28-X 12 actual local IPv4/IPv6 TCP and filesystem FIFO output cases','Real kernel-induced short transfer not observed; arbitrary file/device excluded by contract; no hard real-time or receipt guarantee')
 add('actual-local-display-path','BLOCKED','R28-W actual filesystem-path peer/Xorg gate EPERM; no passing local groups','Authorized capable local host; no bypass')
 return dict(schema='PZDBES-RELEASE-ACCEPTANCE-AUDIT-2',prior_ledger_sha256=digest(pathlib.Path(base)),prior_local_gate_sha256=digest(pathlib.Path(local)),baseline_commit='7a7889ef0a24ffc1a2ca9664a22ebdb2942a6050',dbes_production='NOT_ACCEPTED',project_complete=False,counts=dict(native=len(a),workflow=len(w),additional_sink=len(s)),gates=g,trust='Local evidence ledger only; not a production attestation',next_feasible='R28-Y independent remaining application/runtime contract audit, including review of native stream cancellation and producer-status boundaries; do not bypass external gates')
def main():
 p=argparse.ArgumentParser();p.add_argument('--report',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);p.add_argument('--require-production',action='store_true');a=p.parse_args()
 o=audit(a.report);a.out.write_text(json.dumps(o,sort_keys=True,indent=2)+'\n');print(len(o['gates']),'gate dispositions; DBES production NOT_ACCEPTED')
 return 3 if a.require_production else 0
if __name__=='__main__':sys.exit(main())
