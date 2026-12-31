"""Linux process and filesystem metrics for the disposable VM lab."""
import os,time,shutil
from pathlib import Path

def process(pid):
    root=Path('/proc')/str(pid)
    fields=(root/'stat').read_text().rsplit(')',1)[1].split()
    # stat fields 14, 15, 20, 22, 24. The comm field can contain spaces.
    return dict(pid=pid,start=int(fields[19]),cpu_ns=(int(fields[11])+int(fields[12]))*10**9//os.sysconf('SC_CLK_TCK'),
                threads=int(fields[17]),rss_bytes=int(fields[21])*os.sysconf('SC_PAGE_SIZE'),
                fds=len(os.listdir(root/'fd')))

def snapshot(g,out):
    if g.tpm_process is None or g.tpm_process.poll() is not None:raise RuntimeError('swtpm not running')
    return dict(qemu=process(g.proc.pid),swtpm=process(g.tpm_process.pid),observer=process(os.getpid()),
                lab_free=shutil.disk_usage(g.base).free,output_free=shutil.disk_usage(out).free,
                sleep_ns=time.clock_gettime_ns(time.CLOCK_BOOTTIME)-time.monotonic_ns())
