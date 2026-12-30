"""Read-only availability checks. No server contact, display values or credentials."""
import platform,shutil,os,socket,json
def probe():
    state={'os':platform.freedesktop_os_release().get('PRETTY_NAME'),
           'arch':platform.machine(),
           'commands':{name:bool(shutil.which(name)) for name in
                       ('Xorg','Xwayland','weston','sway','cage','gnome-shell','kwin_wayland','ibus-daemon','fcitx5')},
           'environment_present':{k:bool(os.environ.get(k)) for k in
                                  ('DISPLAY','WAYLAND_DISPLAY','XDG_RUNTIME_DIR','DBUS_SESSION_BUS_ADDRESS')}}
    try:
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM):
            state['unix_stream_socket']='available'
    except OSError as e:
        state['unix_stream_socket']=dict(errno=e.errno,error=e.strerror)
    try:
        a,b=socket.socketpair()
        with a,b:
            a.sendall(b'X')
            state['socketpair']=b.recv(1)==b'X'
    except OSError as e:
        state['socketpair']=dict(errno=e.errno,error=e.strerror)
    return state
if __name__=='__main__':print(json.dumps(probe(),indent=2))
