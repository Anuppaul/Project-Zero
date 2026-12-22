"""Drive GTK through accessibility in a dedicated desktop session."""
import subprocess
import sys
import time
from pathlib import Path
import pyatspi as at

exe = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "pz002/calculator"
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
                                    if w.name == "Project Zero / PZ-002"), None))
    widgets = list(descendants(window))
    buttons = {w.name: w for w in widgets if w.getRole() == at.ROLE_PUSH_BUTTON}
    assert set(buttons) == {"AC", *"⌫%÷789×456−123+±0.="}, list(buttons)
    display = next(w for w in widgets if w.getRole() == at.ROLE_LABEL and w.name == "0")

    def expect(value):
        try:
            wait_for(lambda: display.name == value)
        except TimeoutError:
            raise AssertionError(f"Expected {value}, saw {display.name}")

    for keys, answer in [("25+15=", "40"), ("5−9=", "-4"), ("6×7=", "42"),
                         ("9÷2=", "4.5"), ("5±+2=", "-3"), ("12⌫.5=", "1.5"),
                         ("50%", "0.5"), ("4÷0=", "Cannot divide by 0")]:
        for key in ["AC", *keys]:
            assert buttons[key].queryAction().doAction(0), key
            time.sleep(.1)
        expect(answer)
    buttons["7"].queryAction().doAction(0)
    expect("7")
    wid = subprocess.check_output(["xdotool", "search", "--name", "Project Zero / PZ-002"],
                                  text=True).splitlines()[0]
    subprocess.run(["xdotool", "windowfocus", "--sync", wid, "key", "Escape",
                    "8", "9", "BackSpace", "slash", "2", "Return"], check=True)
    expect("4")
    print("GTK keypad, recovery and keyboard passed")
finally:
    app.terminate()
    app.wait(timeout=5)
