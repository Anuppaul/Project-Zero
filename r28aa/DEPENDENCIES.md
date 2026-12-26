# Exact dependencies
Native runtime: Linux x86-64 kernel, authorized X11 display descriptor,
directory filesystem supporting O_TMPFILE, linkat AT_EMPTY_PATH and fsync.
No shared libraries, interpreter or external application path.
Frozen R28-W v7 producer, R28-X summary and R24-E CSV Profile v2 embedded
unchanged; R28-Z publisher structure retained. Exact v1 catalog
b16fd3b7f97382f1c3526149be993acad084291d0792987bc1e5f52513b9243c
IDs 101 (write_all), 1 (SHA-256) reused, linked by installed native SDK.
External tests depend on previously pinned lab kit, Python, Xorg, Xlib,
unshare/chroot, and kernel seccomp support. No runtime Python.
