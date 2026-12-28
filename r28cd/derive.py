"""External exact-source transformation; preserve all CB supervisor control-flow."""
import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def derive():
    p=ROOT/"r28cb/layout.py";b=p.read_bytes()
    assert hashlib.sha256(b).hexdigest()=="539079631e1755a6dd624d22c05008546481ec9d23157694167c5dd4fa208d7c"
    s=b.decode()
    old='''MODES=[
 ("build-v2","build-v2",2000),("inspect","inspect",2000),("authority-snapshot","authority-snapshot",2000),
 ("lab-as2m","lab-as2m",2000),("lab-fsize512k","lab-fsize512k",2000),("lab-nofile128","lab-nofile128",2000),
 ("lab-timeout","build-v2",250)]'''
    new='''MODES=[
 ("cpu-soft","cpu-soft",6000),("short-inspect","short-inspect",2000),("short","short",2000),
 ("cpu-hard","cpu-hard",6000),("stderr","stderr",2000),("oversize","oversize",2000),
 ("late-reap","late-reap",250),("success","success",2000),("wall","wall",250),("empty","empty",2000)]'''
    replacements=[
      (old,new),("Literal native bounded resource supervisor","LAB ONLY literal native bounded resource supervisor"),
      ("eb1c379a4588de528942d87732fd8fc4f5ba30bacde0ea65f39f3d4f8375dc4d","9e38fc8bf1aff3d55b112dc8c5c9b4948628a89b8c0a62edd3ec49a64bdf8e97"),
      ("r28ca/dbes-resource-guard","r28cd/dbes-lab-worker"),("len(guard)==27980","len(guard)==2086"),
      ("pz-resource-supervisor-guard","pz-resource-lab-worker"),("pz-resource-supervisor-out","pz-resource-lab-out"),
      ("pz-resource-supervisor-err","pz-resource-lab-err"),("dbes-resource-guard","dbes-lab-worker"),
      ("PZRSUP01","PZRSLAB1"),("dbes-resource-supervisor","dbes-lab-supervisor")]
    for a,b in replacements:
        assert s.count(a)==1 if a!="dbes-resource-supervisor" else s.count(a)==2
        s=s.replace(a,b)
    return s
if __name__=="__main__":
    out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    (out/"supervisor_layout.py").write_text(derive())
