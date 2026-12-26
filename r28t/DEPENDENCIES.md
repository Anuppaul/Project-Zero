# Dependency boundary

Runtime unchanged: Linux x86-64 syscalls, authenticated X11 core-protocol server (connected descriptor 3 or absolute Unix socket pathname), stdin/stdout. No compiler, assembler, libc, Xlib, GTK, Qt, shell, Python, procfs or dynamic loader in the native application. No new catalog component or runtime package.

External verification: Python 3, frozen byte layout and native DBES SDK/Core/dispatcher, installed optional MCP 1.29.0 host environment, Xorg dummy video driver, libX11/libXtst, user/network namespaces, chroot, private local sockets. The independent synthetic fault peer is external testing, not a production display server. Physical desktop, compositor/window-manager process, Wayland and complete accessibility remain separately unverified. Existing R28-R production dependency RECORD and external provider gates are not silently changed.
