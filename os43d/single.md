# R43-D endurance report

**COMPLETE_SHORT** · tcg · 1 vCPUs

Requested 300 seconds. KVM 24-hour verification flag is False.

Physical hardware and production release are outside this VM test.

Measured 300.337 s across 413 cycles, 826 edits, 1,861 new frames and 42 compositor restarts.

Largest sample gap 15.832 s. Slowest cycle 2.375 s. Both OS disks, both TPM indices and the final screen matched.

| Process | CPU seconds | Average CPU % | Peak sampled RSS MiB | Peak threads | Peak FDs |
| --- | ---: | ---: | ---: | ---: | ---: |
| qemu | 300.44 | 100.03 | 142.64 | 7 | 25 |
| swtpm | 0.00 | 0.00 | 4.65 | 1 | 9 |
| observer | 14.98 | 4.99 | 155.44 | 2 | 18 |

CPU percentages use one logical processor as 100%.

Minimum free space was 2627.7 MiB in the VM directory and 2627.7 MiB in the report directory.

Final journal digest `c30baab44857da1d1a363436759d3e00466822ce14fa4453014f7f0f08a0d315`.
