# Initial tested candidate

The first candidate used status 1 and attempted cleanup when rename returned
an error. The final implementation conservatively classifies any failed
rename attempt as status 2 (unknown publication outcome), retains any pending
inode, and requires recovery/inspection. Earlier successful-path benchmark
and binaries retained; do not use them in place of final binaries.
Reproduce with bash r21b/reproduce-attempt.sh commit (or get/check/recover).
