# R43-D endurance report

**COMPLETE_SHORT** · tcg · 2 vCPUs

Requested 180 seconds. KVM 24-hour verification flag is False.

Physical hardware and production release are outside this VM test.

Measured 180.539 s across 287 cycles, 574 edits, 1,088 new frames and 29 compositor restarts.

Largest sample gap 15.864 s. Slowest cycle 2.410 s. Both OS disks, both TPM indices and the final screen matched.

| Process | CPU seconds | Average CPU % | Peak sampled RSS MiB | Peak threads | Peak FDs |
| --- | ---: | ---: | ---: | ---: | ---: |
| qemu | 191.11 | 105.85 | 147.23 | 7 | 25 |
| swtpm | 0.00 | 0.00 | 4.90 | 1 | 9 |
| observer | 10.56 | 5.85 | 155.39 | 2 | 18 |

CPU percentages use one logical processor as 100%.

Minimum free space was 2912.3 MiB in the VM directory and 2912.3 MiB in the report directory.

Final journal digest `0c45717a93a13e460eafb1d768d6fe6f816b39ec3fe6dc565bb43dac44a56334`.
