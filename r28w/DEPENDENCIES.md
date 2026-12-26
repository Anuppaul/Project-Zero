# Dependencies

Native v7 and progress fixture: Linux x86-64 system calls, static RX image, NX stack, no ELF interpreter, dynamic library, compiler, assembler, display toolkit, Python, procfs, filesystem staging or runtime service. Pipe path additionally requires pipe2 and splice; stream path requires connected socket and sendto. Existing display uses X11 protocol and borrowed or owned local connection per R28-U/V.

External lab verification only: Python, MCP dependency, existing signed lab deployment and SDK, unshare/chroot, private TCP Xorg and existing test-side Xlib/XTest tools, SHA-256 utilities. The external filesystem acceptance suite retains its previous authorized-host prerequisite. See ../r28v/DEPENDENCIES.md and ../r28r/DEPENDENCIES.md for prior dependency boundaries. No optional dependency integrity or production key-custody gate is cleared here.
