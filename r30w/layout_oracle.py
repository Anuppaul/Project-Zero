import itertools, struct
from oracle_default import flags as map_flags

def pixel(u):return (u*32+500)//1000

def oracle(view, width, source):
    opportunities=map_flags(source.decode());assert len(opportunities)==len(source)+1
    n,c,a,ps,pe,row_count,_,_=struct.unpack_from('<8I',view)
    rows=list(struct.iter_unpack('<IiiiIIII',view[32:]));assert row_count==len(rows)
    groups=[];first=0
    for key,chunk in itertools.groupby(rows,lambda r:r[4:6]):
        block=list(chunk);gid,_,_,_,lo,hi,flags,_=block[0]
        hard=gid==0xffffffff
        preferred=opportunities[hi]==1
        groups.append((first,len(block),lo,hi,sum(r[1] for r in block),flags,hard,preferred))
        first+=len(block)
    line_table=[];group_table=[];cursor={};start=0
    while True:
        pen=0;last_break=None;k=start;kind=0
        while k<len(groups):
            g=groups[k];units=g[4];hard,preferred=g[6:]
            if pixel(pen+units)+(2 if hard else 0)>width:
                if k==start:return None
                k=last_break if last_break is not None else k;kind=1;break
            k+=1;pen+=units
            if hard:kind=2;break
            if preferred:last_break=k
        # Replay from line origin so moved groups receive exact 32px rounding.
        pen=0;xend=0;line_i=len(line_table)
        for g in groups[start:k]:
            first,count,lo,hi,units,flags,hard,_=g
            x0=pixel(pen);pen+=units;xend=pixel(pen)+(2 if hard else 0)
            for b in (c,a):
                if lo<=b<hi:cursor[b]=(line_i,x0+(xend-x0)*(b-lo)//(hi-lo))
            group_table.append((first,count,lo,hi,line_i,x0,xend,flags+(4 if hard else 0)))
        if start==k:
            first=row_count;end=row_count;lo=hi=n
        else:
            first=groups[start][0];last=groups[k-1];end=last[0]+last[1]
            lo=groups[start][2];hi=last[3]
        line_table.append((start,k-start,first,end-first,lo,hi,xend,kind))
        if kind==0:
            for b in (c,a):
                if b==n:cursor[b]=(line_i,xend)
            break
        start=k
    return struct.pack('<8I',n,len(groups),len(line_table),*cursor[c],*cursor[a],0)+b''.join(struct.pack('<8I',*r) for r in line_table+group_table)

