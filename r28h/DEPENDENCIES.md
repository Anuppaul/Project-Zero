# Runtime and laboratory dependencies
Native executable direct DT_NEEDED: libsodium.so.23 (lab 1.0.18).
ELF interpreter /lib64/ld-linux-x86-64.so.2; host libc and loader are
runtime prerequisites. Trusted executable, libraries and environment
required; malicious loader/library injection is outside lab trust.
No other direct dependency and no runtime Python in the native manager.
External byte packing and tests: Python 3.12, cryptography 50.0.0,
Linux x86-64, user namespace/chroot, close_range, memfd seals, flock,
renameat2, fsync, seccomp for injection, and procfs-free test chroot.
Library copies for isolated test are taken from installed lab host and
not distributed or retained. No independent CVE, legal or wheel
attestation, cross-distro ABI promise, or production qualification.
