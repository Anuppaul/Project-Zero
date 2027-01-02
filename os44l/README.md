# Zero Browser v12 · R44-L

[![Two route cards created by the guest script](budget.png)](budget.png)

[Initial page](planner.png) · [Three days](added.png) · [Typing](typed.png) · [Preview](preview.png) · [GET result](results.png) · [Research](../research/R44-L.md)

## What the browser does

The private [Delta Atlas site](interactive44l.py) sends a page with an empty route container. The guest retrieves the stylesheet and script separately. It reads the origin and destination from a nested object and a transport name from an array that also contains a number, a record, a boolean and null. The load listener creates two paragraphs. The second click on **Add a day** creates a new text node for the ferry and day label. The server receives no further request until submission.

A supported example for a page containing `<div id="route"></div>` follows.

```js
const trip={route:{stops:[{from:'Kolkata',to:'Belur'}]}};
const fares=[35,'River ferry',{step:1},true,null];
const city=document.createElement('p');
city.id='origin';
city.className='mode';
const title=document.createTextNode(trip.route.stops[0].from+' to '+trip.route.stops[0].to);
city.appendChild(title);
document.getElementById('route').appendChild(city);
```

## Loading the signed image

Use the [R44-L machine profile](lab44l.py) with this [package](browser.pzapp). **The older loader cannot run v12.** The outer PZAPP006 record and catalog size are unchanged. The [loader extension](extent44l.py) interprets a signed packed code payload only for the browser identity from version 12 onward. Code below and above the original 16-page boundary uses separate virtual ranges. The application retains the original read-only and writable data addresses. Existing document storage remains private and non-executable.

The signed payload must fit 65,536 bytes after packing. The decoded application can occupy up to 23 pages or 92 KiB. This consumes the optional heap portion of the dynamic slot. Heap resizing is refused on extended instances. The browser uses its existing document arena. The loader rejects invalid sizes and malformed runs before publishing a task. The native decoder, interpreter, event dispatch and page mapping are direct x86-64 bytes. Python handles external placement, signing, test origins, VM control and verification.

## Supported document operations

- [JavaScript](js44l.py) supports checked signed integers, literal strings, boolean and null values, nested object and array literals, aliases, simple quoted or identifier keys, numeric indices, length, push and pop. Use numeric expressions for arithmetic and conditions. Text composition accepts supported scalar values. Arrays are dense with at most 60 entries. Objects hold ten fields. Array methods and conversions do not implement every ECMAScript case.
- [Document records](layout44l.py) share 16 persistent slots across containers and created nodes. Callbacks have four additional temporary node slots. Each call or callback can have seven local bindings. Existing limits include a 4 KiB literal arena, 32 globals, eight combined functions and listeners, 128 statements and 12 expression levels. No garbage collector is present.
- Element creation supports p, h1 through h6, div, span, article, section, header, footer, main, ul, li, b, i, em and strong. Nodes accept a simple id or className and up to 356 bytes of content including serialized children. Insertion copies a detached child once. Attached elements with an explicit unique ID can be looked up again. The browser does not maintain a general live DOM tree, reparent nodes or execute created scripts. Raw markup in text and unsupported element names fail closed.
- [Events](events44l.py) snapshot the binding table, 8 KiB record pool and allocation cursors. Failed evaluation restores these and discards the pending document. [Previous restrictions](../os44k/README.md) on form input, history, layout and site compatibility still apply. Public runs use managed HTTPS. Private TLS fixtures have separate signed test packages. Use public test data only.

[Live CERN page](project.png) · [Article](novel.png) · [Search](search.png) · [Link confirmation](confirm.png)

## Reproduce

Use the repository's x86-64 QEMU, OVMF and swtpm 2.0 lab, with Python cryptography and Pillow installed. Run from the repository root with assertions enabled. The first three commands check stored artifacts. Use fresh output directories for live captures.

```sh
(cd os44l && sha256sum -c SHA256SUMS)
python3 -Bu os44l/sign44l.py
python3 -Bu os44l/evidence44l.py
python3 -Bu os44l/packet44l.py
python3 -Bu os44l/script44l.py
python3 -Bu os44l/actions44l.py
python3 -Bu os44l/visits44l.py
python3 -Bu os44l/audit44l.py
python3 -Bu os44l/interactive44l.py interactive-run
python3 -Bu os44l/guard44l.py
python3 -Bu os44l/ceiling44l.py
python3 -Bu os44l/direct44l.py direct-run
python3 -Bu os44l/large44l.py large-run
for mode in book disk images bad
do
  python3 -Bu os44l/regression44l.py "$mode" --capture "regression-$mode"
done
```

The managed network tests use the existing [lab proxy and trust store](../os44f/trust44f.py). The host transport test also expects the public R12 and R13 issuer files in DER format matching [the pins](../os44g/anchors.json). Live pages, issuer validity and search results can change.

```sh
python3 -Bu os44l/check44l.py r12.der r13.der
python3 -Bu os44l/verify44l.py public-run
python3 -Bu os44l/open44l.py --capture manual info.cern.ch httpbin.org/html
```

