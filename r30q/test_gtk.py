"""External GTK scalar-cursor stream adapter regression.

Usage: /usr/bin/python3 -B r30q/test_gtk.py KIT_ROOT /path/to/ime-scalar
KIT_ROOT is the extracted R30-N kit. Synthetic Gdk keys enter a genuine
Gtk.IMContextSimple. A second synthetic Gtk.IMContext supplies multibyte
preedit and scalar cursor positions through actual GTK signals. Neither
test source establishes system IME or physical keyboard qualification.
"""
import hashlib
import os
from pathlib import Path
import socket
import struct
import subprocess as sp
import sys
if not __debug__:
    raise SystemExit('Assertions required')
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "r30p"))
from gtk_oracle import WindowInput, Graphemes, wait, auth_record

PIN = "26ec0c40c4501110441c011b853db90ae353a5ea30004df1a79a733cf4d8ed5b"
HEADER = struct.Struct("<5I")
WIRE = struct.Struct("<4I")


def packet(op, data=b"", a=0, b=0):
    return WIRE.pack(op, len(data), a, b) + data


def run_cli(executable, stream):
    result = sp.run([executable], input=stream, capture_output=True, timeout=5)
    assert not result.stderr, (executable, result.stderr)
    return result.returncode, result.stdout


class SignalStreams:
    def __init__(self, old, new):
        self.old, self.new = old, new
        self.reference, self.candidate = bytearray(), bytearray()
        self.state = bytes(2068)
        self.signals = {"commit": 0, "preedit-changed": 0}
        self.transitions = self.divergent_units = self.interior_refusals = 0

    def transition(self, op, text="", a=0, b=0):
        assert op != 0
        record=packet(op,text.encode("utf-8"),a,b)
        self.reference.extend(record)
        self.candidate.extend(record)
        self.compare()

    def preedit(self, text, pos):
        assert 0 <= pos <= len(text)
        data=text.encode("utf-8")
        byte_pos=len(text[:pos].encode("utf-8"))
        # Only reference stream converts GTK character positions to bytes.
        self.reference.extend(packet(0,data,byte_pos))
        self.candidate.extend(packet(0,data,pos))
        self.divergent_units += (byte_pos != pos)
        self.compare()
        n,c,anchor,m,p=HEADER.unpack_from(self.state)
        assert m==len(data) and p==byte_pos and self.state[1044:1044+m]==data

    def refuse_preedit(self,text,pos):
        # The original stream stays usable; a prohibited interior-grapheme
        # preedit event is tested on a separately replayed prefix.
        data=text.encode("utf-8")
        byte_pos=len(text[:pos].encode("utf-8"))
        assert run_cli(self.old,self.reference+packet(0,data,byte_pos))==(1,b"")
        assert run_cli(self.new,self.candidate+packet(0,data,pos))==(1,b"")
        self.interior_refusals+=1

    def compare(self):
        a=run_cli(self.old,self.reference)
        b=run_cli(self.new,self.candidate)
        assert a[0]==b[0]==0,(a[0],b[0],self.transitions)
        assert len(a[1])==2068 and a[1]==b[1],self.transitions
        self.state=b[1]
        self.transitions+=1

    def text(self):
        n,=struct.unpack_from("<I",self.state)
        return self.state[20:20+n].decode("utf-8")

    def pending(self):
        n,=struct.unpack_from("<I",self.state,12)
        return self.state[1044:1044+n].decode("utf-8")


def run_simple(Gtk,Gdk,old,new):
    one,two=SignalStreams(old,new),SignalStreams(old,new)
    a,b=WindowInput(Gtk,Gdk,one),WindowInput(Gtk,Gdk,two)
    groups=0
    try:
        a.key(ord("A")); a.hex("65"); a.hex("301")
        a.hex("995"); a.hex("9cd"); a.hex("9b7"); a.hex("9bf")
        assert one.text()=="Ae\u0301ক্ষি" and not one.pending()
        groups+=1
        before=one.state
        a.hex_start("62"); assert one.pending()
        a.key(Gdk.KEY_Escape,True); assert one.state==before
        groups+=1
        one.transition(3,a=len(one.text().encode()),b=1)
        a.hex("985"); assert one.text()=="Aঅ"
        one.transition(3,a=0,b=len(one.text().encode()))
        a.hex("995"); a.hex("9bf"); assert one.text()=="কি"
        groups+=1
        one.transition(4); assert not one.text()
        a.key(ord("X")); a.hex("995"); a.hex("9bf"); a.key(ord("Y"))
        assert one.text()=="XকিY"
        one.transition(3,a=1,b=1); one.transition(5); assert one.text()=="XY"
        groups+=1
        one.transition(3,a=0,b=2)
        a.hex_start("9"); assert one.pending()
        a.reset(); assert one.text()=="XY" and not one.pending()
        assert HEADER.unpack_from(one.state)[1:3]==(0,2)
        groups+=1
        before=one.state
        b.key(ord("B")); b.hex("995"); b.hex("9bf")
        assert two.text()=="Bকি" and one.state==before
        other=two.state
        a.key(ord("Z")); assert one.text()=="Z" and two.state==other
        groups+=1
        two.transition(3,a=0,b=1); before=one.state
        b.hex_start("43")
        assert two.pending() and HEADER.unpack_from(two.state)[1:3]==(0,1)
        b.key(Gdk.KEY_Return,True)
        assert two.text()=="Cকি" and not two.pending() and one.state==before
        groups+=1
        one.compare(); two.compare(); groups+=1
    finally:
        a.close(); b.close()
    return groups,one,two


def run_explicit(Gtk,Pango,old,new,oracle):
    class ExplicitPreedit(Gtk.IMContext):
        """Synthetic source using genuine GTK preedit signal marshalling."""
        def __init__(self):
            super().__init__()
            self.value,self.caret="",0
        def do_get_preedit_string(self):
            return self.value,Pango.AttrList(),self.caret
        def stage(self,value,caret):
            self.value,self.caret=value,caret
            self.emit("preedit-changed")
        def cancel(self):
            self.stage("",0)
        def accept(self):
            self.emit("commit",self.value)
            self.cancel()

    state=SignalStreams(old,new)
    window=Gtk.Window(); window.show_all()
    ctx=ExplicitPreedit(); ctx.set_client_window(window.get_window())
    errors=[]

    def guarded(signal,callback):
        def invoke(*args):
            try:
                state.signals[signal]+=1
                callback(*args)
            except Exception as exc:
                errors.append(exc)
        return invoke

    def changed(context):
        text,attrs,pos=context.get_preedit_string()
        assert (text,pos)==(ctx.value,ctx.caret)
        if len(text[:pos].encode("utf-8")) in oracle.stops(text.encode("utf-8")):
            state.preedit(text,pos)
        else:
            state.refuse_preedit(text,pos)

    ctx.connect("preedit-changed",guarded("preedit-changed",changed))
    ctx.connect("commit",guarded("commit",lambda context,text:state.transition(1,text)))
    ctx.focus_in()

    def check():
        if errors:raise errors[0]

    def stage(text,pos):
        ctx.stage(text,pos); check()

    groups=0
    try:
        corpus=["AকিB","Aক্ষিZ","বাংলাA","AঅB","e\u0301কি","আগুন ১২৩"]
        for text in corpus:
            data=text.encode("utf-8")
            for i in range(len(text)+1):
                before=state.state
                stage(text,i)
                if len(text[:i].encode("utf-8")) in oracle.stops(data):
                    assert state.pending()==text
                else:
                    assert state.state==before
            ctx.cancel(); check(); assert not state.pending()
        groups+=1
        state.transition(1,"AকিB")
        state.transition(3,a=len(state.text().encode()),b=1)
        stage("ক্ষিZ",4); assert state.text()=="AকিB"
        ctx.accept(); check()
        assert state.text()=="Aক্ষিZ" and not state.pending()
        groups+=1
        before=state.state
        stage("বাংলাA",len("বাংলা"))
        ctx.cancel(); check(); assert state.state==before
        groups+=1
        state.compare(); groups+=1
    finally:
        ctx.focus_out(); check(); window.destroy()
    assert state.divergent_units>0 and state.interior_refusals>0
    return groups,state


def negative_cli(old,new):
    # Interior cluster carets are not accepted by either implementation.
    # The reference receives the independently converted byte index.
    cases=[("কি",1),("ক্ষি",1),("ক্ষি",2),("e\u0301",1)]
    for text,pos in cases:
        data=text.encode()
        prefix=packet(1,b"A")
        assert run_cli(old,prefix+packet(0,data,len(text[:pos].encode())))==(1,b"")
        assert run_cli(new,prefix+packet(0,data,pos))==(1,b"")
    # Requested scalar index is outside the supplied text. Two examples
    # would fit in byte count, so UTF-8 byte interpretation is not enough.
    for text,pos in [("কি",3),("Aঅ",3),("",1),("A",0xffffffff)]:
        assert run_cli(new,packet(0,text.encode(),pos))==(1,b"")
    print(f"Scalar position refusals: {len(cases)} interior cluster reference/candidate pairs, 4 out-of-range candidates.")


def session(old,new):
    import gi
    gi.require_version("Gtk","3.0")
    gi.require_version("Gdk","3.0")
    gi.require_version("Pango","1.0")
    from gi.repository import Gtk,Gdk,Pango
    oracle=Graphemes()
    try:
        groups,a,b=run_simple(Gtk,Gdk,old,new)
        explicit_groups,c=run_explicit(Gtk,Pango,old,new,oracle)
    finally:
        oracle.close()
    simple=sum(sum(x.signals.values()) for x in (a,b))
    explicit=sum(c.signals.values())
    total=a.transitions+b.transitions+c.transitions
    diff=a.divergent_units+b.divergent_units+c.divergent_units
    print(f"GTK scalar adapter: {groups} IMContextSimple scenario groups, {simple} actual signals; "
          f"{explicit_groups} synthetic explicit-preedit source groups, {explicit} actual GTK signals; "
          f"{total} byte-exact candidate/reference stream comparisons, {diff} preedit scalar/byte position differences; "
          f"{c.interior_refusals} actual GTK signal interior-cluster refusal pairs; ICU {oracle.version}.")
    negative_cli(old,new)


def main():
    kit,new=Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve()
    old=kit/"examples"/"ime-edit"
    assert hashlib.sha256(old.read_bytes()).hexdigest()==PIN
    assert old!=new
    with tempfile.TemporaryDirectory() as tmp:
        t=Path(tmp); auth=t/"auth"; cookie=os.urandom(16)
        display=next(i for i in range(290,340) if not Path(f"/tmp/.X{i}-lock").exists())
        auth.write_bytes(auth_record(cookie,display)); auth.chmod(0o600)
        os.environ.update(DISPLAY=f"127.0.0.1:{display}",XAUTHORITY=str(auth),
                          GDK_BACKEND="x11",NO_AT_BRIDGE="1",LC_ALL="C.UTF-8")
        server=sp.Popen(["Xorg",f":{display}","-config",str(ROOT/"r26e/xorg.conf"),
                         "-noreset","-nolisten","unix","-nolisten","local","-listen","tcp",
                         "-auth",str(auth),"-logfile",str(t/"xorg.log"),"-novtswitch","-sharevts"],
                        stdout=sp.DEVNULL,stderr=sp.DEVNULL)
        try:
            def ready():
                assert server.poll() is None,"private Xorg failed to start"
                try:
                    with socket.create_connection(("127.0.0.1",6000+display),timeout=.2):return True
                except OSError:return False
            wait(ready)
            session(old,new)
        finally:
            if server.poll() is None:
                server.terminate()
                try:server.wait(timeout=5)
                except sp.TimeoutExpired:
                    server.kill();server.wait(timeout=5)


if __name__=="__main__":
    main()
