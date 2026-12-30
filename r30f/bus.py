"""Private nonce TCP bus for an isolated lab. No desktop session needed."""
import subprocess as sp,os,tempfile,pathlib,time,ctypes as C,contextlib
@contextlib.contextmanager
def bus():
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td)
        config=t/'session.conf'
        config.write_text('<busconfig><type>session</type><listen>nonce-tcp:host=127.0.0.1,port=0</listen><auth>DBUS_COOKIE_SHA1</auth><policy context="default"><allow send_destination="*"/><allow receive_sender="*"/><allow own="*"/></policy></busconfig>')
        with sp.Popen(['dbus-daemon','--config-file='+str(config),'--nofork','--print-address'],stdout=sp.PIPE) as daemon:
            try:
                address=daemon.stdout.readline().strip().decode()
                assert address
                os.environ.update(DBUS_SESSION_BUS_ADDRESS=address,AT_SPI_BUS_ADDRESS=address)
                with sp.Popen(['/usr/libexec/at-spi2-registryd']) as registry:
                    try:
                        for _ in range(40):
                            if b'org.a11y.atspi.Registry' in sp.check_output(['dbus-send','--session','--print-reply','--dest=org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus.ListNames']):break
                            time.sleep(.05)
                        else:raise RuntimeError('registry unavailable')
                        yield address
                    finally:
                        if registry.poll() is None:registry.terminate()
            finally:daemon.terminate()

@contextlib.contextmanager
def connection():
    lib=C.CDLL('libdbus-1.so.3');P=C.c_void_p;I=C.c_int
    def fn(name,ret,*args):
        f=getattr(lib,'dbus_'+name);f.argtypes=args;f.restype=ret;return f
    conn=fn('bus_get_private',P,I,P)(0,None);assert conn
    try:
        assert fn('bus_request_name',I,P,C.c_char_p,I,P)(conn,b'org.projectzero.Preferences',4,None)==1
        fd=I();assert fn('connection_get_unix_fd',I,P,C.POINTER(I))(conn,C.byref(fd))
        yield fd.value
    finally:
        fn('connection_close',None,P)(conn)
        fn('connection_unref',None,P)(conn)
