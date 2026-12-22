"""Drive GTK through accessibility in a dedicated desktop session."""
import subprocess
import sys
import time
from pathlib import Path
import pyatspi as at

exe = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "pz001/calculator"
app = subprocess.Popen([exe])


def wait_for(predicate):
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        result = predicate()
        if result:
            return result
        time.sleep(.1)
    raise TimeoutError("GTK control or expected state unavailable")


def descendants(node):
    for child in node:
        if child:
            yield child
            yield from descendants(child)


try:
    desktop = at.Registry.getDesktop(0)
    window = wait_for(lambda: next((w for a in desktop for w in a
                                    if w.name == "Project Zero / PZ-001"), None))
    widgets = list(descendants(window))
    first, second = [w for w in widgets if w.getRole() == at.ROLE_TEXT]
    add, clear = [w for w in widgets if w.getRole() == at.ROLE_PUSH_BUTTON]
    result = next(w for w in widgets if w.name == "Result: -")
    for a, b, expected in [("25", "15", "Result: 40"),
                           ("-1", "4", "Enter 1-9 digits in each field.")]:
        first.queryEditableText().setTextContents(a)
        second.queryEditableText().setTextContents(b)
        add.queryAction().doAction(0)
        wait_for(lambda: result.name == expected)
        clear.queryAction().doAction(0)
        wait_for(lambda: result.name == "Result: -" and
                 not first.queryText().characterCount and not second.queryText().characterCount)
    print("GTK Add, invalid input and Clear passed")
finally:
    app.terminate()
    app.wait(timeout=5)
