"""External read-only Linux service/host ABI preflight; not acceptance."""
import ctypes as C, json, os, shutil, socket, subprocess as sp, sys

def socket_probe(f):
    try:
        obj=f()
        for s in obj if isinstance(obj,tuple) else (obj,):s.close()
        return "available"
    except OSError as e:return f"errno={e.errno}: {e.strerror}"

def command_probe(cmd):
    try:
        p=sp.run(cmd,stdout=sp.PIPE,stderr=sp.STDOUT,text=True,timeout=5)
        return {"exit":p.returncode,"output":p.stdout.strip()}
    except (OSError,sp.TimeoutExpired) as e:return {"error":type(e).__name__}

def library(soname, symbols):
    try:lib=C.CDLL(soname)
    except OSError:return {"available":False,"symbols":{}}
    return {"available":True,"symbols":{s:hasattr(lib,s) for s in symbols}}

def preflight():
    executables={x:bool(shutil.which(x)) for x in ("Xorg","Xwayland","Xvfb","weston","labwc","sway","cage","kwin_wayland","mutter","ibus-daemon","fcitx5","fcitx","dbus-run-session")}
    checks={
        "profile":"actual native XWayland / IBus / Fcitx independent gate preflight only",
        "executables":executables,
        "directory_present":{p:os.path.isdir(p) for p in ("/tmp/.X11-unix","/var/lib/apt/lists","/var/cache/apt/archives")},
        "display_variables_set":{x:bool(os.environ.get(x)) for x in ("DISPLAY","WAYLAND_DISPLAY","WAYLAND_SOCKET","DBUS_SESSION_BUS_ADDRESS","IBUS_ADDRESS")},
        "socket_unix_stream":socket_probe(lambda:socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)),
        "socket_unix_pair":socket_probe(socket.socketpair),
        "socket_tcp":socket_probe(lambda:socket.socket(socket.AF_INET,socket.SOCK_STREAM)),
        "dbus_private_session_probe":command_probe(["dbus-run-session","--","true"]),
        "apt_readonly_install_simulation":command_probe(["apt-get","-s","install","xwayland","weston","ibus","fcitx5"]),
        "libraries":{
            "X11":library("libX11.so.6",("XOpenDisplay","XOpenIM","XCreateIC","XSetICValues","Xutf8LookupString","XFilterEvent","XRegisterIMInstantiateCallback","Xutf8ResetIC","XCreateImage","XPutImage","XGetWindowProperty","XConvertSelection","XSendEvent")),
            "gio":library("libgio-2.0.so.0",("g_dbus_connection_new_for_address_sync","g_dbus_connection_call_sync","g_dbus_connection_signal_subscribe","g_dbus_connection_get_peer_credentials","g_variant_new","g_variant_get","g_main_context_iteration")),
            "dbus":library("libdbus-1.so.3",("dbus_connection_open_private","dbus_connection_send_with_reply_and_block","dbus_connection_add_filter","dbus_connection_read_write_dispatch","dbus_message_iter_init","dbus_message_iter_recurse")),
            "ibus":library("libibus-1.0.so.5",("ibus_get_address","ibus_bus_new","ibus_bus_create_input_context","ibus_input_context_process_key_event")),
        },
    }
    unavailable=[]
    for x in ("Xwayland","ibus-daemon","fcitx5"):
        if not executables[x]:unavailable.append(x+" unavailable")
    if not checks["display_variables_set"]["WAYLAND_DISPLAY"]:unavailable.append("no named Wayland compositor session")
    if checks["socket_unix_stream"]!="available":unavailable.append("ordinary Unix stream socket unavailable")
    if not checks["libraries"]["ibus"]["available"]:unavailable.append("libibus unavailable")
    checks["status"]="BLOCKED" if unavailable else "PREFLIGHT_ONLY"
    checks["blockers"]=unavailable
    checks["acceptance"]="NOT_RUN"
    return checks

if __name__=="__main__":
    data=preflight();print(json.dumps(data,indent=2))
    sys.exit(2 if data["status"]=="BLOCKED" else 0)
