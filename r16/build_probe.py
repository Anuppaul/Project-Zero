"""Insert explicit call references into the existing literal byte fragments."""
import argparse
from pathlib import Path
import subprocess as sp

p=Path(__file__).resolve().parent
root=p.parent
r=root/"r11"; d=root/"r12"; q=root/"r13"; v=root/"r14"
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument("revision",choices=("r14","r16"))
ap.add_argument("--mode",choices=("counts","events","plain"),default="counts")
a=ap.parse_args()
z=v if a.revision=="r14" else p
read=lambda path:path.read_text()
body=read(z/"resources.z")
event=read(z/"events.z")
plot=read((r/"lib" if z==v else z)/"plot.z")
base=read(r/"lib/base.z")
inv="" if z==v else read(p/"invalidation.z")
probe=""
api=""
def replace(s,old,new,count=1):
    if s.count(old)!=count:
        raise ValueError(f"{old!r}: expected {count}, got {s.count(old)}")
    return s.replace(old,new)

if a.mode=="counts":
    probe=read(p/"counters.z")
    body=replace(body,":.Ts ",":.Ts /.qW ")
    body=replace(body,"/.SY ","/.SY /.qH ")
    body=replace(body,":.FS ",":.FS /.qI ")
    body=replace(body,":.XC ",":.XC /.qC ")
    i,j=body.index(":.XC "),body.index(":.Xm ")
    body=body[:i]+replace(body[i:j],">.go","/.qD >.go")+body[j:]
    plot=replace(plot,":.PG ",":.PG /.qJ ")
    if z==v:
        base=replace(base,":.LB ",":.LB /.qA /.qB ")
        i,j=body.index(":.HW "),body.index(":.ac ")
        body=body[:i]+replace(body[i:j],">.lb","/.qA /.qB >.lb",3)+body[j:]
        body=replace(body,":.Bh ",":.Bh /.qG ")
        event=replace(event,"$G >.cq","$G /.qE /.qF >.cq")
        event=replace(event,"FF2425@.cq","/.qE /.qF FF2425@.cq",3)
    else:
        inv=replace(inv,":.iA ",":.iA /.qA ")
        inv=replace(inv,">.lb","/.qB >.lb")
        inv=replace(inv,":.iU ",":.iU /.qG ")
        inv=replace(inv,":.iG ",":.iG /.qE ")
        inv=replace(inv,">.cq","/.qF >.cq")
elif a.mode=="events":
    probe=read(v/"probe.z")
    api="+.Zngtk_tree_model_iter_n_children;\n"
    body=replace(body,":.Ts ",":.Ts /.Zs ")
    body=replace(body,"/.EP BB","/.EP /.Zt BB")
    body=replace(body,":.Ep /.ES ",":.Ep /.ES /.Zu ")
    event=replace(event,"$.Vo >.eR","$.Vo >.eR /.Zf")
fragments=[*(read(f) for f in sorted((r/"lib").glob("*.api"))),
           read(r/"app/resources.api"),read(d/"delta.api"),read(q/"lazy.api"),
           read(z/"events.api"),
           read(p/"invalidation.api") if z==p else "",api,
           *([read(r/"app/report.api")] if a.mode=="events" else []),
           read(v/"objects.z"),base,read(v/"cpu.z"),read(r/"lib/gpu.z"),
           read(d/"groups.z"),read(r/"lib/io.z"),plot,read(v/"process.z"),
           read(d/"sensors.z"),read(r/"lib/store.z"),read(r/"lib/system.z"),
           read(d/"rows.z"),read(d/"metrics.z"),read(v/"lazy.z"),read(q/"pages.z"),
           read(v/"read.z"),event,inv,probe,body,read(r/"app/style.z"),read(v/"ui.xml")]
sp.run([r/"zero"],input="".join(fragments).encode(),check=True)
