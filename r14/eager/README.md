# Eager filter experiment

This first R14 variant attaches sort and filter models at startup. The final R14 executable constructs them on first use. Both variants use the same one-second timer and active Apps protocol. Keep the two benchmark series separate. Host load varied across sessions.

[Raw samples](run/samples.csv) · [Summary](run/summary.csv) · [Native event trace](run/events.csv)

Reproduce from r14 using a temporary copy of the build recipe. This redirects the six modified inputs to this subdirectory and checks the recorded ELF hash.

```sh
sed -e 's@events.api objects.z@eager/events.api eager/objects.z@' \
    -e 's@ lazy.z @ eager/lazy.z @' \
    -e 's@ events.z resources.z @ eager/events.z eager/resources.z @' \
    -e 's@ ui.xml @ eager/ui.xml @' build.sh | bash | sha256sum
head -1 eager/SHA256SUMS
python3 summarize.py eager/run | diff -u eager/run/summary.csv -
```
