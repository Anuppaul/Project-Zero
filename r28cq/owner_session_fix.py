"""External R28-BJ Xauthority selection compatibility; no native changes."""
import hashlib
import importlib.util
import pathlib
import re
import sys

ROOT=pathlib.Path(__file__).resolve().parent.parent
FROZEN=ROOT/'r28bj/owner_session.py'
PIN='2f497e1fa32105bec82c213470d4ec79de8f6b2b68d045c9fc26f44c4ebd09b4'

def load_frozen():
    if hashlib.sha256(FROZEN.read_bytes()).hexdigest()!=PIN:
        raise ValueError('frozen owner collector identity mismatch')
    spec=importlib.util.spec_from_file_location('frozen_owner_session',FROZEN)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def require(ok,message):
    if not ok:raise ValueError(message)

def cookie_from_selected_output(raw,number):
    """Only use output of xauth list for the already-selected local DISPLAY.

    Xauthority entries with a zero-length display-number field are printed
    with an empty suffix. xauth itself selects eligible entries; still require
    one unique normalized MIT cookie across all returned applicable records.
    Native code independently authenticates to the connected local X server.
    """
    require(type(raw) is bytes and len(raw)<=65536,'authorization output bound')
    require(type(number) is str and re.fullmatch(r'0|[1-9][0-9]{0,2}',number) is not None,'invalid local display number')
    exact=rb'[^\x00-\x20\x7f]+:'+number.encode()+rb'(?:\.[0-9]+)?'
    wildcard=rb'[^\x00-\x20\x7f]+:'
    cookies=set()
    for row in raw.splitlines():
        if not row.strip():continue
        parts=row.split()
        require(len(parts)==3,'invalid authorization record')
        name,protocol,cookie=parts
        if protocol!=b'MIT-MAGIC-COOKIE-1':continue
        require(re.fullmatch(exact,name) is not None or re.fullmatch(wildcard,name) is not None,'wrong display record')
        require(re.fullmatch(rb'[0-9a-fA-F]{32}',cookie) is not None,'invalid authorization record')
        cookies.add(bytes.fromhex(cookie.decode('ascii')))
    require(len(cookies)==1,'missing or ambiguous authorized cookie')
    return cookies.pop()

def main():
    try:
        b=load_frozen()
    except (OSError,ValueError):
        print('Frozen owner collector unavailable or identity mismatch.',file=sys.stderr)
        return 1
    # Scoped to this standalone Python owner process; frozen source unmodified.
    # The original local socket, bounded xauth query, seal, native admission,
    # witness, packet, verifier and review contracts continue to apply.
    b.cookie_from_output=cookie_from_selected_output
    return b.main()

if __name__=='__main__':sys.exit(main())
