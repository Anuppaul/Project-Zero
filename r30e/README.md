# Native navigation controls

![Actual authenticated Xorg capture](preview.png)

Run `sh r30e/verify.sh` from the repository root in the [isolated Linux x86-64 lab](../r30dc/README.md). The GUI test uses a temporary authenticated dummy Xorg server listening on TCP. Use an isolated network. The native window takes a connected X stream on FD 3 and a 16-byte cookie on stdin. Python packs literal instruction bytes, prepares relocation requests and tests the native output externally.

## Using the window

Tab and Shift+Tab cycle through the tabs, season dropdown, menu and data view. An underline shows focus. Click a tab or use Left and Right to switch views. The list has one column and the table has two. Click a cell or use arrows, Home, End, Page Up and Page Down. Scroll with the wheel or press the upper or lower half of the scroll track to page. The thumb indicates the viewport.

Click Spring or Autumn to change the dataset. The menu jumps to the first or last row or opens a reset confirmation. Open either popup with Return, Space or Down. Arrows and Tab cycle items. Return or Space commits and Escape cancels. Clicking outside dismisses a popup. The modal ignores background clicks and wheel input. Reset restores Spring, Table and the first cell. Cancel returns focus to the menu.

## SysV v1 contract

All routines return i64. Inputs are u32 except the mutable record pointers. Supply valid writable mapped records. Invalid calls return -22 without changing the record.

* **219** takes (grid pointer, op, row argument, column argument). A grid holds six u32 words in order, row count 1..65536, visible rows 1..count, columns 1..256, selected row, selected column and first visible row. All indexes start at zero. The viewport must fit and contain the selection. Ops 0..11 respectively validate, up, down, left, right, first, last, page up, page down, pick, scroll up and scroll down. Only pick takes nonzero arguments, relative to the viewport. Paging moves selection by the visible count and minimally reveals it. Scrolling moves the viewport by one and clips selection into it. Returns the selected absolute row.
* **220** takes (choice pointer, op, index). The four u32 words are count 1..256, committed index, open flag 0/1 and pending index. Closed records have equal indexes. Op 1 opens a closed record. Ops 2..5 require an open record and respectively go back, advance, accept or cancel. Op 6 directly commits an index in either state. Other operations require index zero. Navigation wraps. Commit returns one plus the selected index. Other successful operations return zero.
* **221** takes (x, y, origin x, origin y, packed cell size, packed cell count). Width and column count occupy the low 16 bits. Height and row count occupy the high 16 bits. Each is positive. Half-open bounds yield a packed row and column with row high, column low, or -1 for a miss.

The [example](window.py) binds these components to two 12-row datasets, six visible rows, fixed-size cells and a 640 by 544 design scaled to a maximum of 768 per axis. It uses the R30-D label, focus and coordinate routines. Menu actions, rendering and modal routing are in the native consumer. Variable row heights, thumb dragging, nested menus and OS-level modality are outside this profile.
