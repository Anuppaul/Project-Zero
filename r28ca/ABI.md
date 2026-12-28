# Fixed guard ABI (lab)

Static dbes-resource-guard SELECTOR, exactly one argument. FDs 0,1,2 standard
I/O; 3 administrative parent; 4 managed parent; 5 signed anchor.
The underlying frozen dispatcher validates ownership, privacy and separation.
More FDs are closed. No caller path, arbitrary executable, profile values
or environment is accepted.

| Selector | Dispatcher command | Profile |
| --- | --- | --- |
| build-v2 | author-build-v2 | normal |
| inspect | author-inspect | normal |
| authority-snapshot | author-authority-snapshot | normal |
| lab-as2m | author-build-v2 | AS 2 MiB |
| lab-fsize512k | author-build-v2 | FSIZE 512 KiB |
| lab-nofile128 | author-build-v2 | NOFILE 128 |

Normal CPU 2 s, FSIZE 4 MiB, CORE 0, NOFILE 512, AS 64 MiB.
Lab profiles change only the named limit. Both kernel ceilings equal each
fixed value; inherited lower ceilings fail closed rather than being raised.
No limit is advertised as an RSS/cgroup or wall-clock guarantee.

| Exit | Guard setup refusal |
| ---: | --- |
| 64 | Argument or selector |
| 65 | Required FD absent or close_range failed |
| 66 | Inherited soft/hard ceiling below fixed profile |
| 67 | Kernel limit request/readback or no_new_privs failed |
| 68 | Embedded memfd creation/copy/seal/readback failed |
| 69 | execveat refused |

No setup stdout/stderr. A successful exec replaces the guard and the
downstream exit/output protocol is unchanged. Signals and limit errors
from the downstream process are not converted into authenticated outcomes.
Setup codes are guard convention, not independent provenance evidence.
