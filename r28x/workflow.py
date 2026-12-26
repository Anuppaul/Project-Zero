"""External isolated Xorg controls and direct kernel-pipe application composition."""
import importlib.util,json,os,select,signal,socket,subprocess as sp,sys,tempfile,time
from pathlib import Path
R=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('frozen_geometry',R.parent/'r28t/gui_test.py')
G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G);B=G.B
def summary(rows):
 return dict(rows=len(rows),first=list(rows[0]) if rows else None,last=list(rows[-1]) if rows else None,min=list(map(min,zip(*rows))) if rows else None,max=list(map(max,zip(*rows))) if rows else None)
def profile(rows):
 n=len(rows);return dict(bytes=n*21,rows=n,fields=n*3,empty_fields=0,quoted_fields=0,min_columns=3 if n else 0,max_columns=3 if n else 0,ragged_rows=0)
def jsonline(d):return (json.dumps(d,separators=(',',':'))+'\n').encode()
def main(jail,report):
 jail=Path(jail).resolve();report=Path(report);results=[]
 def ok(n):results.append(n);print(n,flush=True)
 B.setup_loopback()
 with tempfile.TemporaryDirectory() as tmp:
  t=Path(tmp);cookie=os.urandom(16);num=next(i for i in range(97,200) if not Path(f'/tmp/.X{i}-lock').exists());port=6000+num
  auth=t/'auth';auth.write_bytes(B.auth_record(cookie,num));auth.chmod(0o600)
  os.environ.update(DISPLAY=f'127.0.0.1:{num}',XAUTHORITY=str(auth))
  with (t/'server.out').open('wb') as log:
   server=sp.Popen(['Xorg',f':{num}','-config',str(B.R/'xorg.conf'),'-noreset','-nolisten','unix','-nolisten','local','-listen','tcp','-auth',str(auth),'-logfile',str(t/'xorg.log'),'-novtswitch','-sharevts'],stdout=log,stderr=log)
   children=[];d=None
   try:
    def ready():
     if server.poll() is not None:raise AssertionError((t/'server.out').read_text())
     try:socket.create_connection(('127.0.0.1',port),timeout=.2).close();return True
     except OSError:return False
    B.wait(ready);d=G.Display();d.press(0xffc9)
    for consumer,mode in [('inventory-summary.elf','mixed'),('csv-profile.elf','mixed'),('inventory-summary.elf','empty'),('csv-profile.elf','empty'),('inventory-summary.elf','cancel'),('inventory-summary.elf','disconnect')]:
     rd,wr=os.pipe()
     try:
      q=sp.Popen(['chroot',str(jail),'/'+consumer],stdin=rd,stdout=sp.PIPE,stderr=sp.PIPE);children.append(q)
      p=B.launch(jail/'v7.elf',port,cookie,stdout=wr);children.append(p)
     finally:os.close(rd);os.close(wr)
     w=B.wait(lambda:d.windows()[0] if d.windows() else None);assert p.poll() is None and q.poll() is None
     d.focus(w);d.ring(w,0);rows=[]
     def export(want):
      d.click_canvas(w,255,302);d.ring(w,7);rows.append(want)
      assert q.poll() is None and not select.select([q.stdout],[],[],.08)[0]
     if mode!='empty':
      d.click_canvas(w,435,94);d.ring(w,1);export((1,0,0))
     if mode=='mixed':
      d.resize(w,740,520);d.ring(w,7)
      d.click_canvas(w,435,154);d.ring(w,3);d.press(0xff0d,0xffe1)
      d.click_canvas(w,435,214);d.ring(w,5);export((1,10001,1))
      d.click_canvas(w,270,94);d.ring(w,0);export((0,10001,1))
      d.click_canvas(w,80,302);d.ring(w,6);export((0,0,0))
      # Duplicate explicit record; not a transaction or delta.
      export((0,0,0))
      d.click_canvas(w,435,214);d.ring(w,5) # unexported edit must not leak to stream
     assert q.poll() is None and not select.select([q.stdout],[],[],.08)[0]
     if mode=='cancel':p.send_signal(signal.SIGTERM);expected=143
     elif mode=='disconnect':d.killclient(d.d,w);d.sync(d.d,0);expected=3
     else:d.click_canvas(w,430,302);expected=0
     assert p.wait(timeout=5)==expected and not p.stderr.read()
     out,err=q.communicate(timeout=5);assert q.returncode==0 and not err
     want=jsonline(summary(rows) if consumer.startswith('inventory') else profile(rows))
     assert out==want,(consumer,mode,out,want)
     B.wait(lambda:not d.windows())
     ok(f'direct kernel pipe v7 -> {consumer} {mode}: producer={expected}, consumer=0, exact report')
     if mode=='mixed':
      (report/(consumer+'.json')).write_bytes(out)
      if consumer.startswith('inventory'):(report/'expected-snapshots.csv').write_bytes(b''.join(B.row(*r) for r in rows))
    # Report produced by consumer is not evidence of successful producer exit.
    ok('workflow acceptance requires both exit statuses; cancellation and disconnect are not successful workflows')
   finally:
    if d is not None:
     try:d.close(d.d)
     except Exception:pass
    for p in children:
     if p.poll() is None:p.kill();p.wait()
    if server.poll() is None:server.terminate();server.wait(timeout=5)
 (report/'workflow.txt').write_text('\n'.join(results)+'\n')
if __name__=='__main__':main(*sys.argv[1:])
