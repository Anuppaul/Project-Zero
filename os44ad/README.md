# Zero Browser v30 · R44-AD

Zero OS can now display and submit the search form in the HTML Google sent to this guest. Google returned an enable-JavaScript page for `saturn`. **Google results and onward navigation remain open.** The address bar's separate Brave search did reach an external page.

| Live step | Guest frame | What the test checks |
|---|---|---|
| Enter `google.com` | [Homepage](google-home.png) | Final HTTPS address, decoded page, input and submit control |
| Focus the input and type `saturn` | [Entry](google-entry.png) | Editable field with caret |
| Press Enter | [Google response](google-query.png) | Final query URL and Google’s interstitial |
| Type `example domain` in the address bar | [Brave results](follow-results.png) | Search result for Example Domains |
| Click the result | [Confirmation](follow-destination.png) | Visible IANA destination |
| Click the address | [IANA](follow-opened.png) | HTTPS 200, expected address, heading and documentation text |

[![Zero OS showing the live Google form in HTML mode](google-entry.png)](google-entry.png)

## How it works

[The guest scanner](portable44ad.py) checks for specific byte sequences associated with unsupported page content, including nonce scripts, module scripts and embedded SVG. It does this before scheduling dependencies. A match selects a visible HTML mode with scripts and remote assets off. The guest rebuilds a small document from the response and hands it to the native layout and event engines. There are no per-site page templates. A miss uses the prior active renderer. The [journal test](journal.log) follows a long HTTPS link and runs a script on the next page.

The scanner uses exact, case-sensitive triggers. It can miss pages, select unnecessarily, flatten structure and make text visible that the original CSS would hide. It omits site styling, images, script-generated content and most controls. It preserves ASCII and a subset of Bengali text. It accepts at most 720,640 input bytes for this mode, 314 source bytes per URL and 47 bytes per short field name or label. Other parser, renderer and transport limits still apply. The visible address is limited to 63 bytes. This is an experimental browser for public test data. Avoid entering personal information or credentials.

Only root-relative GET actions with simple named text fields are reconstructed. Hidden values and POST bodies are omitted. User clicks can follow absolute HTTPS links in this mode. Top-level redirects can additionally prepend the exact label `www.` to the original host. The API redirect policy stays separate. See [navigation](navigation44ad.py), [events](events44ad.py) and the [study](../research/R44-AD.md).

## Reproduce

Use the full repository, x86-64 Linux, Python with assertions, Pillow and cryptography, and the existing QEMU, OVMF and swtpm 2.0 lab. Run from the repository root with fresh output directories. Public tests use the existing [managed network trust setup](../os44f/trust44f.py). Network access, provider responses, ranking and certificate validity can change. The Google probe reports the response separately from the success of navigation.

```sh
(cd os44ad && sha256sum -c SHA256SUMS)
python3 -Bu os44ad/sign44ad.py
python3 -Bu os44ad/evidence44ad.py
for test in compat packet script actions visits wire audit fieldcheck responsecheck listcheck policycheck
do
  python3 -Bu "os44ad/${test}44ad.py"
done
for test in google follow verify journal direct interactive journey pair reuse
do
  python3 -Bu "os44ad/${test}44ad.py" "v30-$test"
done
```

[Transport checks](checked.log) use `python3 -Bu os44ad/check44ad.py r12.der r13.der` with the [pinned issuer files](../os44g/anchors.json). For the external comparisons use the [v29 reference setup](../os44ac/README.md#external-references) with v30 scripts.

```sh
for test in sitecheck formcheck apicheck binarycheck valuecheck jobcheck interop stylecheck eventcheck
do
  python3 -Bu "os44ad/${test}44ad.py"
done
python3 -Bu os44ad/oracle44ad.py --matrix --strict
python3 -Bu os44ad/compare44ad.py --matrix --strict
```

The last command reports known differences against html5lib and exits 1. [Chromium](oracle.log) and [html5lib](compare.log) are external references for selected DOM probes. They do not render these screenshots. The evidence verifier checks the recorded sessions and frame hashes. It does not rerun a VM.
