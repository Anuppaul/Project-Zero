# R26-B: Native file and event service SDK
Six reusable literal machine-code components, an extended pinned catalog, and an independent NativeRelay app. The existing selector and Core are unchanged. See [ABI](ABI.md), [component inventory](services.json), [report](../research/R26-B.md), and [frozen acceptance](PLAN.md).

From the repository root (Linux x86-64):
```sh
PIN=b16fd3b7f97382f1c3526149be993acad084291d0792987bc1e5f52513b9243c
r26a/pz-sdk "$PIN" < r26b/fixtures/relay.pzs > /tmp/native-relay
cmp /tmp/native-relay r26b/fixtures/relay.elf
r25g/pz-core inspect < /tmp/native-relay
chmod +x /tmp/native-relay
sh r26b/verify.sh
```
The pin is the retained independently trusted catalog digest; do not derive trust from unreviewed requests. Execution requires explicit inherited descriptors and the request in ABI.md; the test harness supplies them and compares actual file/pipe bytes. Python is external byte-layout/verification only, never a delivered runtime. Namespace/chroot tests require Linux user/PID/mount namespace and chroot support. Signal tests run the reviewed native probe directly. The prior R23-A storage/network standalone tools remain separately versioned; this milestone does not claim their integrated consumption, physical durability, general sandbox safety or production acceptance.
