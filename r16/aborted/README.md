# Excluded observer attempt
The first run recorded two R13 control windows, then stopped on an AttributeError caused by calling .stat() on a file stream. No application failed. The observer was corrected to use os.fstat(log.fileno()) and all three matched triplets were rerun in a new isolated X11 session. This incomplete observation is not pooled with the completed benchmark.
