# Native form controls and bilingual labels

Starting from 00da2e8, [R30-D-C](../r30dc/README.md) adds four reusable RX records to the expanded SDK. The [inventory](../r30dc/inventory.txt) confirms all 118 earlier descriptors and payloads. The current 122 records comprise 109 executable and 13 read-only entries, including the frozen 20. The frozen release is unchanged.

The [verification script](../r30dc/verify.sh) ran the D-A and D-B regressions and reproduced all new fixture bytes. The native selector linked the 925,352-byte form application and pz-core inspected it. Catalog SHA-256 is 8cc585ea1630cfb904a33f2812eaaad23746991027b9187cdea212669e164574. [Checksums](../r30dc/SHA256SUMS) include the window, capture, source and test dependencies.

* 20,000 seeded focus cases and 32 single-enabled controls.
* 1,000 overlapping palette copies with separate invalid bank, extent, pointer and color checks.
* 3,680 key routes against the routing contract and the inherited input mapper.
* 100 label frames compared pixel-for-pixel with separate direct calls to 181 and 182. This checks composition and shares their shaping and raster implementations. Malformed, overlong, multiline and too-wide cases were also exercised.
* Authenticated dummy Xorg and XTest verified mixed Latin and Bengali input, deletion of a Bengali grapheme, line insertion and deletion, tab traversal both ways, ignored typing on a button, pointer and keyboard selection, theme changes, resized targeting, close and disconnect. A repeat capture matched the [saved frame](../r30dc/preview.png).

An early implementation incorrectly treated UTF-8 input as scalar records. A second problem passed byte length as the selection endpoint. The tested window now passes UTF-8 bytes to the shaper and takes selection endpoints from grapheme records.

R30-D remains open. Next integrate the D-A checkbox, radio group, slider, toggle and progress display with these focus and palette contracts and the chart in one live consumer. Test capture, release outside controls, disabled controls and resize during interaction before reassessing the gate. The historical text suites and physical desktop were not requalified here.
