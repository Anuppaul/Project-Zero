"""External qualification harness only. All product operations are frozen native ELFs."""
if not __debug__:
    raise RuntimeError("Assertions required")
import hashlib
import importlib.util
import json
import os
import resource
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("bd_oracle", ROOT / "r28bd/test.py")
BD = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BD)
H, P, AI, AJ, AK, AN, AT, AU, AV, AW, BA, BB, BC = (
    BD.H, BD.P, BD.AI, BD.AJ, BD.AK, BD.AN, BD.AT, BD.AU, BD.AV,
    BD.AW, BD.BA, BD.BB, BD.BC)
B, G = H.T.B, H.T.G
NATIVE = {
    "gui": ROOT / "r28an/fixtures/leased-publisher.elf",
    "verify": ROOT / "r28at/fixtures/envelope-verify.elf",
    "publish": ROOT / "r28au/fixtures/envelope-publish.elf",
    "inspect": ROOT / "r28av/fixtures/envelope-inspect.elf",
    "resync": ROOT / "r28aw/fixtures/envelope-resync.elf",
    "super-inspect": ROOT / "r28ba/fixtures/supervised-resync-inspect.elf",
    "super-publish": ROOT / "r28bb/fixtures/supervised-resync-publish.elf",
    "stored-inspect": ROOT / "r28bc/fixtures/stored-supervised-resync-inspect.elf",
    "stored-resync": ROOT / "r28bd/fixtures/stored-supervised-resync.elf",
}
# Reads performed by the external oracle must not alter the selected atime.
def read_exact(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOATIME | os.O_NOFOLLOW)
    try:
        with os.fdopen(fd, "rb", closefd=False) as f:
            return f.read()
    finally:
        os.close(fd)

def snapshot(paths):
    return [(AV.meta(p), hashlib.sha256(read_exact(p)).digest()) for p in paths]

def context(name, token, status, evidence):
    return [name, token, str(status), evidence["stored_name"],
            evidence["envelope"]["envelope_body_sha256"],
            str(evidence["stored_device"]), str(evidence["stored_inode"])]

def expected(report):
    return dict(digest=report["envelope"]["supervised_body_sha256"],
                device=report["stored_device"], inode=report["stored_inode"])

def chain(fd, afd, ofd, pfd, events, publications, name, token, code, outcome, label, case):
    # Native supervisor -> independently verified raw envelope.
    st, raw = BD.produce(fd, afd, name, token, code, outcome)
    verified = json.loads(AT.verify(NATIVE["verify"], fd, afd, name, token, st, raw, code))
    assert verified["supervisor_wait_status"] == st
    assert verified["envelope_body_sha256"] == hashlib.sha256(raw[:-32]).hexdigest()
    q, target = events / label, publications / label
    # Publish only actual supervisor bytes, with real injected post-link fault if selected.
    if case in ("first-prelink", "first-postlink"):
        h = AU.Barrier(NATIVE["publish"], [name, token, str(st), label], fd, afd, ofd, raw, 74)
        try:
            if case == "first-postlink":
                h.next()
                h.fail(8)
            else:
                h.fail(3)
        finally:
            h.close()
        if case == "first-prelink":
            assert not q.exists()
            AV.inspect(NATIVE["inspect"], fd, afd, ofd, name, token, st, q, raw, 7)
            AU.publish(NATIVE["publish"], fd, afd, ofd, name, token, st, raw, label, code)
    else:
        AU.publish(NATIVE["publish"], fd, afd, ofd, name, token, st, raw, label, code)
    assert read_exact(q) == raw
    base = snapshot([q])
    AU.publish(NATIVE["publish"], fd, afd, ofd, name, token, st, raw, label, 7)
    assert snapshot([q]) == base
    seen = json.loads(AV.inspect(NATIVE["inspect"], fd, afd, ofd, name, token, st, q, raw, code))
    assert seen["envelope"] == verified
    ctx = context(name, token, st, seen)
    direct = json.loads(AW.resync(NATIVE["resync"], fd, afd, ofd, name, token, st, q, raw, code,
        digest=ctx[4], device=ctx[5], inode=ctx[6]))
    assert direct["envelope"] == seen["envelope"] and direct["sync_checked"] == 2
    assert snapshot([q]) == base
    # Actual sealed second-level producer/verifier; standalone inspector corroborates.
    sst, payload = BA.actual(fd, afd, ofd, ctx, code, code)
    verified2 = json.loads(BA.inspect(NATIVE["super-inspect"], fd, afd, ofd, ctx, sst, payload, code))
    assert verified2["supervisor_wait_status"] == sst
    assert verified2["supervised_body_sha256"] == hashlib.sha256(payload[:-32]).hexdigest()
    if case in ("second-prelink", "second-postlink"):
        h = BB.Barrier(NATIVE["super-publish"], [*ctx, str(sst), label], fd, afd, ofd, pfd, payload, 74)
        try:
            if case == "second-postlink":
                h.next()
                h.next()
                h.fail(8)
            else:
                h.fail(3)
        finally:
            h.close()
        if case == "second-prelink":
            assert not target.exists()
            BC.inspect(NATIVE["stored-inspect"], fd, afd, ofd, pfd, ctx, sst, target, payload, 7)
            # Explicit fresh publication, not automatic retry.
            BB.run(NATIVE["super-publish"], fd, afd, ofd, pfd, ctx, sst, payload, code, label)
    else:
        BB.run(NATIVE["super-publish"], fd, afd, ofd, pfd, ctx, sst, payload, code, label)
    assert read_exact(target) == payload
    frozen = snapshot([q, target])
    # No replace even when replaying exact same valid receipt.
    BB.run(NATIVE["super-publish"], fd, afd, ofd, pfd, ctx, sst, payload, 7, label)
    checked = json.loads(BC.inspect(NATIVE["stored-inspect"], fd, afd, ofd, pfd, ctx, sst, target, payload, code))
    assert checked["envelope"] == verified2
    exp = expected(checked)
    if case in ("final-sync-failure", "final-crash"):
        h = BB.Barrier(NATIVE["stored-resync"], BD.arguments(ctx, sst, target, payload, **exp),
                       fd, afd, ofd, pfd, b"", 74)
        try:
            h.next()
            if case == "final-crash":
                h.crash()
                assert os.read(h.rd, 65536) == b""
            else:
                h.fail(8)
        finally:
            h.close()
        # Only a fresh independent inspection supplies the retry context.
        again = json.loads(BC.inspect(NATIVE["stored-inspect"], fd, afd, ofd, pfd, ctx, sst, target, payload, code))
        assert again == checked
        exp = expected(again)
    for _ in range(2):
        result = json.loads(BD.run(NATIVE["stored-resync"], fd, afd, ofd, pfd, ctx, sst, target, payload, code, **exp))
        assert result["envelope"] == checked["envelope"]
        assert [result[k] for k in ("sync_attempted", "sync_completed", "sync_checked")] == [2, 2, 2]
        assert result["stored_inode"] == checked["stored_inode"]
        assert snapshot([q, target]) == frozen
    assert snapshot([q]) == base
    return ctx, sst, payload, target, exp

def main(report):
    B.setup_loopback()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    results = []
    def ok(label):
        results.append(label)
        print(label, flush=True)
    cases = ("clean", "gui-uncertain", "first-prelink", "first-postlink", "second-prelink", "second-postlink", "final-sync-failure", "final-crash")
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        cookie = os.urandom(16)
        num = next(i for i in range(97, 200) if not Path(f"/tmp/.X{i}-lock").exists())
        port = 6000 + num
        auth = t / "auth"
        auth.write_bytes(B.auth_record(cookie, num))
        auth.chmod(0o600)
        os.environ.update(DISPLAY=f"127.0.0.1:{num}", XAUTHORITY=str(auth))
        with (t / "server.out").open("wb") as log:
            server = subprocess.Popen(["Xorg", f":{num}", "-config", str(B.R / "xorg.conf"),
                "-noreset", "-nolisten", "unix", "-nolisten", "local", "-listen", "tcp",
                "-auth", str(auth), "-logfile", str(t / "xorg.log"), "-novtswitch", "-sharevts"],
                stdout=log, stderr=log)
            display = None
            children = []
            try:
                def ready():
                    if server.poll() is not None:
                        raise AssertionError((t / "server.out").read_text())
                    try:
                        socket.create_connection(("127.0.0.1", port), timeout=.2).close()
                        return True
                    except OSError:
                        return False
                B.wait(ready)
                display = G.Display()
                display.press(0xffc9)
                for mode in ("summary", "profile"):
                    for case in cases:
                        base = t / (mode + "-" + case)
                        base.mkdir(mode=0o700)
                        dest, authority, fd, afd = AK.dirs(base)
                        events, publications = base / "events", base / "publications"
                        events.mkdir(mode=0o700)
                        publications.mkdir(mode=0o700)
                        ofd = os.open(events, os.O_RDONLY | os.O_DIRECTORY)
                        pfd = os.open(publications, os.O_RDONLY | os.O_DIRECTORY)
                        try:
                            with socket.create_connection(("127.0.0.1", port), timeout=3) as sock:
                                sock.setblocking(True)
                                p, _ = AK.launch(NATIVE["gui"], fd, afd, mode, cookie=cookie, display=sock,
                                    preexec=AI.reject(74, 16, 4) if case == "gui-uncertain" else None)
                            children.append(p)
                            w = B.wait(lambda: display.windows()[0] if display.windows() else None)
                            display.focus(w)
                            display.ring(w, 0)
                            busy = chain(fd, afd, ofd, pfd, events, publications, "bundle", "0"*64, 10, 12, "busy", "clean")
                            AN.probe(dest, blocked=True)
                            AN.probe(authority, blocked=True)
                            P.nofile(dest)
                            P.nofile(authority)
                            display.click_canvas(w, 435, 94); display.ring(w, 1)
                            display.click_canvas(w, 255, 302); display.ring(w, 7)
                            display.resize(w, 740, 520); display.ring(w, 7)
                            display.click_canvas(w, 435, 154); display.ring(w, 3)
                            display.press(0xff0d, 0xffe1)
                            display.click_canvas(w, 435, 214); display.ring(w, 5)
                            display.click_canvas(w, 255, 302); display.ring(w, 7)
                            display.click_canvas(w, 80, 302); display.ring(w, 6)
                            display.click_canvas(w, 255, 302); display.ring(w, 7)
                            P.nofile(dest); P.nofile(authority)
                            if mode == "summary":
                                display.click_canvas(w, 430, 302)
                            else:
                                display.press(0xff1b)
                            P.finish(p, 8 if case == "gui-uncertain" else 0)
                            B.wait(lambda: not display.windows())
                            q, r = dest/"bundle", authority/"bundle"
                            raw = H.expected([(1,0,0),(1,10001,1),(0,0,0)], mode)
                            assert read_exact(q) == raw and read_exact(r) == AK.record(dest, "bundle", raw)
                            tok = BD.intent(fd, afd, dest, authority, "bundle")
                            original = snapshot([q, r])
                            final = chain(fd, afd, ofd, pfd, events, publications, "bundle", tok, 0, 0, "final", case)
                            # Historical busy and later success must not be interchangeable, even
                            # with valid stored bytes and same four held directory identities.
                            ctx, st, payload, target, exp = final
                            BD.run(NATIVE["stored-resync"], fd, afd, ofd, pfd, busy[0], st, target, payload, 13,
                                   preexec=AI.reject(74, trap=True), **exp)
                            BD.run(NATIVE["stored-resync"], fd, afd, ofd, pfd, ctx, st, target, payload, 13,
                                   preexec=AI.reject(74, trap=True), **busy[4])
                            assert snapshot([q, r]) == original
                            assert read_exact(q) == raw and read_exact(r) == AK.record(dest, "bundle", raw)
                            assert {x.name for x in events.iterdir()} == {"busy", "final"}
                            assert {x.name for x in publications.iterdir()} == {"busy", "final"}
                            AN.probe(dest); AN.probe(authority)
                            ok(f"actual private Xorg {mode} {case}: busy and final native chains, cross-context refusal, exact preservation")
                        finally:
                            for f in (fd, afd, ofd, pfd):
                                os.close(f)
            finally:
                if display is not None:
                    try:
                        display.close(display.d)
                    except Exception:
                        pass
                for p in children:
                    if p.poll() is None:
                        p.kill(); p.wait()
                if server.poll() is None:
                    server.terminate(); server.wait(timeout=5)
    report.write_text("\n".join(results) + "\n")

if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
