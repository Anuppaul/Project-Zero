# Zero Browser v11 · R44-K

[![Computed price and style change in the guest](budget.png)](budget.png)

[First load](planner.png) · [First click](added.png) · [Typing](typed.png) · [Preview](preview.png) · [GET response](results.png) · [Research](../research/R44-K.md)

## Interactive pages

The private [Delta Atlas test site](interactive44k.py) serves HTML, CSS and JavaScript separately. Open the interactive test below to replay the session. The browser calculates the price inside Zero OS. The two clicks on **Add a day** change two days at $70 into four at $140. The second click also switches the label's CSS class. Typing a destination updates the note before any GET request.

This portion of the delivered script illustrates how the interpreter passes a record and array into a function. The parameter names live only while the function is executing. The subtotal remains on the original object after the call.

```js
function price(model,fees){
 const daily=fees[0];
 let total=model.days*daily;
 model.subtotal=total;
 return model.subtotal;
}
```

## Public layout

[![CERN World Wide Web project in the guest](project.png)](project.png)

With the network grant enabled, open `info.cern.ch` and choose **Browse the first website**. The heading and links come from the original HTML. The browser fits text and a neighbouring link on one line when their measured widths allow it. End scrolls to the final section. Left and Right traverse the previous and next online visits.

[CERN home](cern.png) · [End of document](project_end.png) · [Article](novel.png) · [Search](search.png) · [Confirmation](confirm.png)

## Runtime and boundaries

- [Interpreter](js44k.py) uses explicit x86-64 bytes and [branch relocations](edges44k.py). Python packages and tests the code externally. No compiler, assembler, host script runtime or JIT runs the document.
- A document can hold 32 global bindings and 16 aggregate records. Object literals support up to ten identifier keys with signed 32-bit values or immutable literal strings. Dot assignment can add numeric fields. Strings share 4 KiB including length words. Dense arrays hold up to 60 signed integers each, with checked indices, length, single-value push and nonempty pop. Use push to grow an array.
- Named functions accept zero to three positional arguments, either integer expressions or named aggregates. Exact arity is required. A call has up to seven function-scoped integer locals and an optional integer return. Function and listener definitions share eight slots of up to 936 source bytes each. Each execution budget allows 128 statements, eight nested calls or blocks and 12 expression levels.
- [DOM](events44k.py) resolves quoted IDs through getElementById or a simple #id selector. Text leaves support textContent, innerText, append, prepend and replaceChildren with one text expression. A paragraph or heading leaf can be removed. className and setAttribute for class replace an existing quoted value with one safe class token. Failed handler evaluation restores the bindings and aggregate records and discards pending markup. A field edit is a separate action.
- [Layout](controls44k.py) combines adjacent eligible text and link runs in one parent. It preserves separate geometry for decorated anchors, flex and grid items. Long addresses can still be clipped visually. This implementation has no general inline formatting algorithm, browser-standard DOM tree, arbitrary node creation, nested object literals, mixed arrays, floating-point numbers, prototype chain, closures, promises or modules. Unsupported code can prevent a page from loading.
- [Earlier limits](../os44j/README.md) include GET only, 48 actions, 47 ASCII bytes per input, 16 online history entries, a 768 KiB handler source limit, 1 MiB static source and 1,024 paint commands. Use only public test data. Revisiting a page can repeat its query string.

## Reproduce

Use the repository's x86-64 QEMU, OVMF and swtpm 2.0 lab, with Python cryptography and Pillow installed. Run from the repository root with assertions enabled. The first three commands check stored artifacts. Use fresh output directories for live captures.

```sh
(cd os44k && sha256sum -c SHA256SUMS)
python3 -Bu os44k/sign44k.py
python3 -Bu os44k/evidence44k.py
python3 -Bu os44k/script44k.py
python3 -Bu os44k/actions44k.py
python3 -Bu os44k/visits44k.py
python3 -Bu os44k/audit44k.py
python3 -Bu os44k/interactive44k.py interactive-run
python3 -Bu os44k/guard44k.py
python3 -Bu os44k/direct44k.py direct-run
python3 -Bu os44k/large44k.py large-run
for mode in book disk images bad
do
  python3 -Bu os44k/regression44k.py "$mode" --capture "regression-$mode"
done
```

The managed network tests use the existing [lab proxy and trust store](../os44f/trust44f.py). The host transport test also expects the public R12 and R13 issuer files in DER format matching [the pins](../os44g/anchors.json). Live pages, issuer validity and search results can change.

```sh
python3 -Bu os44k/check44k.py r12.der r13.der
python3 -Bu os44k/verify44k.py public-run
python3 -Bu os44k/open44k.py --capture manual info.cern.ch httpbin.org/html
```

The public run uses managed HTTPS. Four private tests use temporary issuers and disposable packages. Production trust, general website compatibility, KVM, hardware and endurance qualification remain open.
